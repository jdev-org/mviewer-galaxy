"""Exercise existing-certificate HTTPS locally without touching system services."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml

ANSIBLE_ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which('ansible-playbook'), 'Ansible requis')
class ExistingCertificateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='galaxy-tls-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.nginx = self.root / 'etc/nginx'
        for directory in ('sites-available', 'sites-enabled'):
            (self.nginx / directory).mkdir(parents=True)
        role = ANSIBLE_ROOT / 'roles/nginx'
        for filename in ('site.yml', 'migrate_site.yml'):
            tasks = yaml.safe_load((role / 'tasks' / filename).read_text())
            for task in tasks:
                for module in ('ansible.builtin.file', 'ansible.builtin.template',
                               'ansible.builtin.copy'):
                    if module in task:
                        task[module].pop('owner', None)
                        task[module].pop('group', None)
                if 'ansible.builtin.template' in task:
                    task['ansible.builtin.template']['src'] = str(role / 'templates/galaxy.conf.j2')
            serialized = yaml.safe_dump(tasks, sort_keys=False)
            (self.root / filename).write_text(
                serialized.replace('/etc/nginx/', str(self.nginx) + '/')
                .replace('/etc/logrotate.d/', str(self.root / 'logrotate') + '/'))
        play = dict(
            hosts='localhost', connection='local', become=False, gather_facts=False,
            vars_files=[str(ANSIBLE_ROOT / 'group_vars/all' / name) for name in
                        ('common.yml', 'mviewer.yml', 'mviewerstudio.yml', 'nginx.yml', 'geoserver.yml')],
            tasks=[{'ansible.builtin.import_tasks': 'site.yml'}],
            handlers=[dict(name='Validate and reload nginx',
                           **{'ansible.builtin.debug': {'msg': 'Simulation du rechargement'}})],
        )
        self.playbook = self.root / 'test.yml'
        self.playbook.write_text(yaml.safe_dump([play], sort_keys=False))

    def run_play(self):
        return subprocess.run(['ansible-playbook', str(self.playbook), '-i', 'localhost,',
                               '-e', '@' + str(self.root / 'tls.yml')],
                              cwd=ANSIBLE_ROOT, capture_output=True, text=True)

    def configure_tls(self):
        certificate = self.root / 'fullchain.pem'
        private_key = self.root / 'privkey.pem'
        play = yaml.safe_load(self.playbook.read_text())
        play[0]['vars'] = {
            'nginx_https_enabled': True,
            'nginx_https_manage_certificate': False,
            'galaxy_public_scheme': 'https',
            'nginx_server_name': 'cartes.example.org',
            'nginx_https_certificate_path': str(certificate),
            'nginx_https_private_key_path': str(private_key),
        }
        (self.root / 'tls.yml').write_text(yaml.safe_dump(play[0]['vars']))
        return certificate, private_key

    def test_existing_certificate_enables_443_without_certbot(self):
        certificate, private_key = self.configure_tls()
        certificate.touch()
        private_key.touch()
        # Exercise the HTTPS workflow too. Any certificate-management operation
        # that is accidentally executed must fail before touching the host.
        source = ANSIBLE_ROOT / 'roles/nginx/tasks/https.yml'
        tasks = yaml.safe_load(source.read_text())
        for task in tasks:
            for module in ('ansible.builtin.apt', 'ansible.builtin.command',
                           'ansible.builtin.copy', 'ansible.builtin.file',
                           'ansible.builtin.systemd_service'):
                if module in task:
                    del task[module]
                    task.pop('changed_when', None)
                    task['ansible.builtin.fail'] = {'msg': 'Gestion du certificat exécutée'}
        serialized = yaml.safe_dump(tasks, sort_keys=False)
        (self.root / 'https.yml').write_text(
            serialized.replace('/etc/nginx/', str(self.nginx) + '/'))
        current = self.nginx / 'sites-available/mviewergalaxy'
        current.write_text('configuration existante')
        (self.nginx / 'sites-enabled/mviewergalaxy').symlink_to(current)
        play = yaml.safe_load(self.playbook.read_text())
        play[0]['tasks'] = [{'ansible.builtin.import_tasks': 'https.yml'}]
        self.playbook.write_text(yaml.safe_dump(play, sort_keys=False))
        result = self.run_play()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        config = (self.nginx / 'sites-available/mviewergalaxy').read_text()
        self.assertIn('listen 443 ssl;', config)
        self.assertIn('listen [::]:443 ssl;', config)
        self.assertIn(f'ssl_certificate {certificate};', config)
        self.assertIn(f'ssl_certificate_key {private_key};', config)
        self.assertIn('return 301 https://cartes.example.org$request_uri;', config)

    def test_missing_certificate_preserves_existing_site(self):
        self.configure_tls()
        current = self.nginx / 'sites-available/mviewergalaxy'
        current.write_text('configuration existante')
        result = self.run_play()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Vérifier nginx_https_certificate_path', result.stdout)
        self.assertEqual(current.read_text(), 'configuration existante')


if __name__ == '__main__':
    unittest.main()
