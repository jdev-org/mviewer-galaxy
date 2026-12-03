"""Integration checks using disposable containers and the local PostGIS image.

Run from the repository root: python3 -m unittest discover -s docker/tests -v
"""

import json
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
import uuid


DOCKER_DIR = Path(__file__).resolve().parents[1]


def docker(*args):
    return subprocess.run(
        ['docker', *args], check=True, capture_output=True, text=True,
    ).stdout.strip()


class PostgresDeploymentTests(unittest.TestCase):
    def deploy(self, database=None, username=None, allowed_clients=None,
               listen_addresses=None, volume=None):
        # Render Compose with isolated env files, never the deployment secrets.
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            for name in ('proxy', 'keycloak', 'mviewerstudio'):
                (project / f'.envs-{name}').write_text('')
            settings = 'POSTGRES_PASSWORD=cluster-test\nGALAXY_PASSWORD=owner-test\n'
            if database is not None:
                settings += f'GALAXY_DATABASE={database}\n'
            if username is not None:
                settings += f'GALAXY_USERNAME={username}\n'
            if allowed_clients is not None:
                settings += f'POSTGRES_ALLOWED_CLIENTS={allowed_clients}\n'
            if listen_addresses is not None:
                settings += f'POSTGRES_LISTEN_ADDRESSES={listen_addresses}\n'
            (project / '.envs-postgres').write_text(settings)
            config = json.loads(docker(
                'compose', '--project-directory', directory,
                '--env-file', '/dev/null', '-f', str(DOCKER_DIR / 'docker-compose.yml'),
                '--profile', 'postgres', 'config', 'postgres', '--format', 'json',
            ))['services']['postgres']

        name = f'galaxy-postgres-test-{uuid.uuid4().hex}'
        if volume is None:
            volume = docker('volume', 'create', f'{name}-data')
            self.addCleanup(docker, 'volume', 'rm', volume)
        self.addCleanup(docker, 'rm', '-fv', name)
        args = ['run', '-d', '--name', name]
        for key, value in config['environment'].items():
            args.extend(['-e', f'{key}={value}'])
        args.extend([
            '-v', f'{volume}:/var/lib/postgresql/data',
            '-v', f'{DOCKER_DIR / "postgres/20-galaxy.sh"}:/docker-entrypoint-initdb.d/20-galaxy.sh:ro',
            '-v', f'{DOCKER_DIR / "postgres/configure-network.sh"}:/opt/galaxy/configure-network.sh:ro',
            '--entrypoint', config['entrypoint'][0],
            config['image'], *config['entrypoint'][1:], *config['command'],
        ])
        docker(*args)
        for _ in range(60):
            try:
                # TCP becomes available after all initialization scripts finish.
                docker('exec', name, 'pg_isready', '-h', '127.0.0.1', '-U', 'postgres')
                docker('exec', name, 'sh', '-ec',
                       config['healthcheck']['test'][1].replace('$$', '$'))
                return name
            except subprocess.CalledProcessError:
                time.sleep(0.5)
        self.fail('PostgreSQL did not become ready within 30 seconds')

    def verify_owner(self, container, database, username):
        result = docker(
            'exec', '-e', 'PGPASSWORD=owner-test', container,
            'psql', '-h', '127.0.0.1', '-U', username, '-d', database,
            '-At', '-v', 'ON_ERROR_STOP=1', '-c',
            "SELECT current_database(), current_user, "
            "pg_get_userbyid(datdba) = current_user, rolsuper, rolcreatedb, rolcreaterole "
            "FROM pg_database JOIN pg_roles ON rolname = current_user "
            "WHERE datname = current_database(); "
            "SELECT count(*) FROM pg_extension WHERE extname = 'postgis'; "
            "CREATE TABLE owner_check (id integer); DROP TABLE owner_check;",
        )
        self.assertIn(f'{database}|{username}|t|f|f|f', result)
        self.assertIn('1', result.splitlines())

    def test_custom_database_and_owner_survive_restart(self):
        database, username = 'custom-db', 'custom-owner'
        container = self.deploy(database, username)
        self.verify_owner(container, database, username)
        docker('restart', container)
        for _ in range(60):
            try:
                docker('exec', container, 'pg_isready', '-h', '127.0.0.1', '-U', 'postgres')
                break
            except subprocess.CalledProcessError:
                time.sleep(0.5)
        self.verify_owner(container, database, username)

    def test_defaults_for_existing_password_only_env_files(self):
        container = self.deploy()
        self.verify_owner(container, 'donneessig', 'usersig')

    def remote_connection(self, container):
        address = docker('inspect', '-f', '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}', container)
        return docker(
            'run', '--rm', '-e', 'PGPASSWORD=owner-test',
            '--entrypoint', 'psql', 'postgis/postgis:17-3.7',
            '-h', address, '-U', 'usersig', '-d', 'donneessig', '-At', '-c', 'SELECT 1',
        )

    def test_network_variables_apply_to_existing_volume(self):
        first = self.deploy()
        self.assertEqual(self.remote_connection(first), '1')
        volume = docker('inspect', '-f', '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}{{.Name}}{{end}}{{end}}', first)
        docker('stop', first)
        second = self.deploy(allowed_clients='192.0.2.10,2001:db8::/64', volume=volume)
        self.verify_owner(second, 'donneessig', 'usersig')
        rules = docker(
            'exec', '--user', 'postgres', second, 'psql', '-U', 'postgres', '-At', '-c',
            "SELECT count(*) FROM pg_hba_file_rules WHERE error IS NOT NULL; "
            "SELECT address FROM pg_hba_file_rules WHERE auth_method = 'scram-sha-256';",
        ).splitlines()
        self.assertEqual(rules[0], '0')
        self.assertIn('192.0.2.10', rules)
        self.assertIn('2001:db8::', rules)
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.remote_connection(second)
        self.assertIn('pg_hba.conf rejects connection', error.exception.stderr)

    def test_listen_addresses_and_empty_client_list(self):
        container = self.deploy(allowed_clients='', listen_addresses='127.0.0.1,::1')
        self.verify_owner(container, 'donneessig', 'usersig')
        settings = docker(
            'exec', '--user', 'postgres', container, 'psql', '-U', 'postgres', '-At', '-c',
            'SHOW listen_addresses; SHOW config_file; SHOW hba_file;',
        ).splitlines()
        self.assertEqual(settings, [
            '127.0.0.1,::1', '/etc/galaxy-postgres/postgresql.conf',
            '/etc/galaxy-postgres/pg_hba.conf',
        ])
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.remote_connection(container)
        self.assertIn('Connection refused', error.exception.stderr)

    def test_invalid_network_variable_is_rejected(self):
        for variable, value in (
            ('POSTGRES_ALLOWED_CLIENTS', '192.0.2.10 trust'),
            ('POSTGRES_LISTEN_ADDRESSES', "localhost'"),
            ('POSTGRES_ALLOWED_CLIENTS', '127.0.0.1\nhost all all all trust'),
        ):
            with self.subTest(variable=variable, value=value):
                with self.assertRaises(subprocess.CalledProcessError) as error:
                    docker(
                        'run', '--rm', '-e', f'{variable}={value}',
                        '-v', f'{DOCKER_DIR / "postgres/configure-network.sh"}:/opt/galaxy/configure-network.sh:ro',
                        '--entrypoint', 'bash', 'postgis/postgis:17-3.7',
                        '/opt/galaxy/configure-network.sh', 'postgres',
                    )
                self.assertRegex(error.exception.stderr, 'Invalid POSTGRES_|must contain a single line')


if __name__ == '__main__':
    unittest.main()
