#!/usr/bin/python
"""Remplacer un administrateur GeoServer sans supprimer le dernier accès valide."""

import base64
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from ansible.module_utils.basic import AnsibleModule


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, url):
        self.url = url.rstrip('/') + '/rest/'
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def request(self, credentials, path, method='GET', payload=None):
        authorization = base64.b64encode((':'.join(credentials)).encode()).decode('ascii')
        request = urllib.request.Request(
            self.url + path, method=method,
            data=ET.tostring(payload, encoding='utf-8') if payload is not None else None,
            headers={'Authorization': 'Basic ' + authorization,
                     'Accept': 'application/xml', 'Content-Type': 'application/xml'})
        with self.opener.open(request, timeout=10) as response:
            return response.read()

    def users(self, credentials, path):
        try:
            document = self.request(credentials, path)
        except urllib.error.HTTPError as error:
            if error.code in (401, 403):
                return None
            raise
        root = ET.fromstring(document)
        if root.tag.rsplit('}', 1)[-1] != 'users':
            raise ValueError('La réponse ne correspond pas à l’API des utilisateurs GeoServer.')
        return {node.text for node in root.iter()
                if node.tag.rsplit('}', 1)[-1] == 'userName'}

    def roles(self, credentials, path):
        return {node.text for node in ET.fromstring(self.request(credentials, path)).iter()
                if node.tag.rsplit('}', 1)[-1] == 'role'}


def migrate_admin(client, desired, bootstrap, user_service='default', role_service='default',
                  admin_role='ADMIN', remove_bootstrap=True, check_mode=False,
                  verify_attempts=10, sleep=time.sleep):
    for name in (desired[0], bootstrap[0], user_service, role_service, admin_role):
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]{0,127}', name) or name == 'root':
            raise ValueError('Nom de compte, service ou rôle GeoServer invalide.')
    if not desired[1].strip() or '\x00' in desired[1]:
        raise ValueError('Renseigner le mot de passe du nouvel administrateur dans le Vault.')
    if remove_bootstrap and desired[0] == bootstrap[0]:
        raise ValueError('Le nouvel administrateur et le compte à supprimer doivent être distincts.')
    quote = lambda value: urllib.parse.quote(value, safe='')
    users_path = 'security/usergroup/service/' + quote(user_service)
    roles_path = 'security/roles/service/' + quote(role_service)
    users = client.users(desired, users_path + '/users')
    changes = []
    if users is None:
        if not bootstrap[1]:
            raise ValueError('Les nouveaux accès ne fonctionnent pas. Renseigner geoserver_bootstrap_admin_password pour créer ou réparer le compte.')
        users = client.users(bootstrap, users_path + '/users')
        if users is None:
            raise ValueError('Aucun des deux comptes ne dispose des accès administrateur. Ancien compte conservé.')
        if admin_role not in client.roles(bootstrap, roles_path):
            raise ValueError('Le rôle administrateur configuré est absent du service de rôles. Ancien compte conservé.')
        exists = desired[0] in users
        changes.append('update_user' if exists else 'create_user')
        current_roles = client.roles(bootstrap, roles_path + '/user/' + quote(desired[0]))
        if admin_role not in current_roles:
            changes.append('admin_role')
        if not check_mode:
            payload = ET.Element('user')
            ET.SubElement(payload, 'userName').text = desired[0]
            ET.SubElement(payload, 'password').text = desired[1]
            ET.SubElement(payload, 'enabled').text = 'true'
            path = '/user/' + quote(desired[0]) if exists else '/users'
            client.request(bootstrap, users_path + path, 'POST', payload)
            if admin_role not in current_roles:
                client.request(bootstrap, roles_path + '/role/' + quote(admin_role)
                               + '/user/' + quote(desired[0]), 'POST')
            for attempt in range(verify_attempts):
                verified = client.users(desired, users_path + '/users')
                if verified is not None:
                    users = verified
                    break
                if attempt + 1 < verify_attempts:
                    sleep(1)
            else:
                raise ValueError('Les nouveaux accès administrateur ne sont pas validés. Ancien compte conservé ; relancer avec les accès actuels.')

    # En simulation, les nouveaux accès restent hypothétiques : aucune suppression.
    if remove_bootstrap and bootstrap[0] in users:
        changes.append('remove_bootstrap_user')
        if not check_mode:
            # Tous les appels suivants utilisent exclusivement le NOUVEAU compte validé.
            old_roles = client.roles(desired, roles_path + '/user/' + quote(bootstrap[0]))
            for role in sorted(old_roles):
                client.request(desired, roles_path + '/role/' + quote(role)
                               + '/user/' + quote(bootstrap[0]), 'DELETE')
            client.request(desired, users_path + '/user/' + quote(bootstrap[0]), 'DELETE')
            remaining = client.users(desired, users_path + '/users')
            if remaining is None or bootstrap[0] in remaining:
                raise ValueError('Impossible de confirmer la suppression de l’ancien compte. Vérifier les accès et relancer.')
    return changes


def main():
    module = AnsibleModule(argument_spec=dict(
        url=dict(type='str', required=True),
        username=dict(type='str', required=True),
        password=dict(type='str', required=True, no_log=True),
        bootstrap_username=dict(type='str', default='admin'),
        bootstrap_password=dict(type='str', default='', no_log=True),
        user_service=dict(type='str', default='default'),
        role_service=dict(type='str', default='default'),
        admin_role=dict(type='str', default='ADMIN'),
        remove_bootstrap=dict(type='bool', default=True),
    ), supports_check_mode=True)
    p = module.params
    client = Client(p['url'])
    desired = (p['username'], p['password'])
    bootstrap = (p['bootstrap_username'], p['bootstrap_password'])
    try:
        deadline = time.monotonic() + 60
        while True:
            try:
                client.users(desired, 'security/usergroup/service/'
                             + urllib.parse.quote(p['user_service'], safe='') + '/users')
                break
            except (urllib.error.URLError, TimeoutError) as error:
                if isinstance(error, urllib.error.HTTPError) and error.code < 500:
                    raise
                if time.monotonic() >= deadline:
                    raise
                time.sleep(1)
        changes = migrate_admin(client, desired, bootstrap, p['user_service'], p['role_service'],
                                p['admin_role'], p['remove_bootstrap'], module.check_mode)
        module.exit_json(changed=bool(changes), changes=changes, username=p['username'])
    except urllib.error.HTTPError as error:
        module.fail_json(msg='Erreur REST GeoServer HTTP {} pendant la gestion des administrateurs. Vérifier les accès et les services de sécurité.'.format(error.code))
    except ValueError as error:
        module.fail_json(msg=str(error))
    except (OSError, ET.ParseError):
        module.fail_json(msg='Impossible de gérer les administrateurs GeoServer. Vérifier le service et ses journaux.')


if __name__ == '__main__':
    main()
