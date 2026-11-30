#!/usr/bin/python
"""Remove only the configured Galaxy database and role through local psql."""
import json
import os
from pathlib import PurePath

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.galaxy_database import read_configuration


def removal_plan(query, database, username):
    # Reuse name validation, without requiring a password for local peer auth.
    read_configuration('unused-local-auth', database, username)
    db = query("SELECT oid FROM pg_database WHERE datname = '" + database + "';")
    role_text = query("SELECT row_to_json(r) FROM (SELECT oid, rolsuper, rolcreaterole, rolreplication "
                      "FROM pg_roles WHERE rolname = '" + username + "') r;")
    role = json.loads(role_text) if role_text else None
    if role and any(role[key] for key in ('rolsuper', 'rolcreaterole', 'rolreplication')):
        raise ValueError('Le compte SQL est privilégié ; refus de le supprimer comme compte applicatif Galaxy.')
    if db:
        protected = query("SELECT datistemplate FROM pg_database WHERE oid = " + str(int(db)) + ';')
        if protected == 't':
            raise ValueError('Refus de supprimer une base template.')
    if role:
        target = str(int(db)) if db else '0'
        dependencies = query(
            "SELECT count(*) FROM pg_shdepend WHERE refclassid = 'pg_authid'::regclass "
            "AND refobjid = " + str(int(role['oid'])) +
            " AND NOT (dbid = " + target + " AND dbid <> 0) "
            "AND NOT (classid = 'pg_database'::regclass AND objid = " + target + ');')
        if int(dependencies):
            raise ValueError('Le compte SQL possède des dépendances hors de la base Galaxy ; aucune suppression effectuée.')
    return bool(db), bool(role)


def main():
    module = AnsibleModule(argument_spec=dict(
        database=dict(type='str', required=True), username=dict(type='str', required=True),
        port=dict(type='int', default=5432), socket_dir=dict(type='path', default='/var/run/postgresql'),
    ), supports_check_mode=True)
    psql = module.get_bin_path('psql', required=True)
    prefix = [module.get_bin_path('runuser', required=True), '-u', 'postgres', '--'] if os.geteuid() == 0 else []

    def query(sql):
        argv = prefix + [psql, '--no-psqlrc', '--no-password', '--quiet', '--tuples-only', '--no-align',
                         '--set=ON_ERROR_STOP=1', '--username=postgres', '--dbname=postgres',
                         '--host=' + module.params['socket_dir'], '--port=' + str(module.params['port'])]
        rc, stdout, stderr = module.run_command(argv, data=sql)
        if rc:
            module.fail_json(msg='Échec PostgreSQL pendant la désinstallation. Vérifier le cluster, le port et ses journaux.', detail=stderr.strip())
        return stdout.strip()

    database, username = module.params['database'], module.params['username']
    try:
        db_exists, role_exists = removal_plan(query, database, username)
    except ValueError as error:
        module.fail_json(msg=str(error))
    config_file = query('SHOW config_file;')
    version, cluster = PurePath(config_file).parts[-3:-1]
    if not module.check_mode:
        if db_exists:
            query('DROP DATABASE "' + database + '" WITH (FORCE);')
        if role_exists:
            query('DROP ROLE "' + username + '";')
    module.exit_json(changed=db_exists or role_exists, database=database, username=username,
                     config_file=config_file, version=version, cluster=cluster)


if __name__ == '__main__':
    main()
