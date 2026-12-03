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


if __name__ == '__main__':
    unittest.main()
