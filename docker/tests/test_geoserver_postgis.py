"""Verify the Docker catalogue task against disposable GeoServer and PostGIS services."""

import base64
import json
from pathlib import Path
import subprocess
import time
import unittest
import urllib.error
import urllib.request
import uuid

import test_postgres


DOCKER_DIR = Path(__file__).resolve().parents[1]
IMAGE = 'docker.osgeo.org/geoserver:3.0.2'
docker = test_postgres.docker


class GeoServerPostgisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = test_postgres.PostgresDeploymentTests()
        cls.addClassCleanup(fixture.doCleanups)
        cls.postgres = fixture.deploy('custom-db', 'custom-owner')
        cls.network = docker('network', 'create', f'galaxy-catalog-test-{uuid.uuid4().hex}')
        cls.addClassCleanup(docker, 'network', 'rm', cls.network)
        docker('network', 'connect', '--alias', 'postgres', cls.network, cls.postgres)
        # Disconnect before removing the network; PostgreSQL is cleaned up last.
        cls.addClassCleanup(docker, 'network', 'disconnect', cls.network, cls.postgres)
        cls.geoserver = f'galaxy-geoserver-test-{uuid.uuid4().hex}'
        cls.addClassCleanup(docker, 'rm', '-fv', cls.geoserver)
        docker(
            'run', '-d', '--name', cls.geoserver, '--network', cls.network,
            '--network-alias', 'geoserver', '-p', '127.0.0.1::8080',
            '-e', 'INSTALL_EXTENSIONS=false', '-e', 'SKIP_DEMO_DATA=true',
            '-e', 'EXTRA_JAVA_OPTS=-Xms128m -Xmx512m -XX:-UseBASE64Intrinsics', IMAGE,
        )
        port = json.loads(docker('inspect', cls.geoserver))[0]['NetworkSettings']['Ports']['8080/tcp'][0]['HostPort']
        cls.base = f'http://127.0.0.1:{port}/geoserver/rest/'
        cls.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(120):
            try:
                cls.request('about/version.json')
                return
            except OSError:
                time.sleep(0.5)
        raise AssertionError('GeoServer did not start within 60 seconds')

    @classmethod
    def request(cls, path):
        credentials = base64.b64encode(b'admin:geoserver').decode()
        req = urllib.request.Request(cls.base + path, headers={'Authorization': f'Basic {credentials}'})
        with cls.opener.open(req, timeout=5) as response:
            return json.load(response)

    def configure(self, **overrides):
        settings = {
            'GALAXY_DATABASE': 'custom-db', 'GALAXY_USERNAME': 'custom-owner',
            'GALAXY_PASSWORD': 'owner-test', 'GEOSERVER_ADMIN_USER': 'new-admin',
            'GEOSERVER_ADMIN_PASSWORD': 'not-configured-yet',
            'GEOSERVER_BOOTSTRAP_ADMIN_USER': 'admin',
            'GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD': 'geoserver',
        }
        settings.update(overrides)
        args = ['run', '--rm', '--network', self.network]
        for name, value in settings.items():
            args.extend(['-e', f'{name}={value}'])
        return docker(
            *args, '-v', f'{DOCKER_DIR / "geoserver/ConfigurePostgis.java"}:/opt/galaxy/ConfigurePostgis.java:ro',
            '--entrypoint', 'java', IMAGE, '/opt/galaxy/ConfigurePostgis.java',
        )

    def test_create_update_and_connect_using_database_owner(self):
        self.assertIn('connection verified', self.configure())
        self.assertIn('connection verified', self.configure(
            GEOSERVER_ADMIN_USER='admin', GEOSERVER_ADMIN_PASSWORD='geoserver',
            GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD='unused-bootstrap-password',
        ))
        stores = self.request('workspaces/donnessig/datastores.json')['dataStores']['dataStore']
        self.assertEqual([store['name'] for store in stores], ['postgis'])
        store = self.request('workspaces/donnessig/datastores/postgis.json')['dataStore']
        parameters = {entry['@key']: entry['$'] for entry in store['connectionParameters']['entry']}
        self.assertEqual(parameters['database'], 'custom-db')
        self.assertEqual(parameters['user'], 'custom-owner')
        self.assertEqual(parameters['host'], 'postgres')
        connections = docker(
            'exec', '--user', 'postgres', self.postgres, 'psql', '-At', '-c',
            "SELECT count(*) FROM pg_stat_activity WHERE usename = 'custom-owner' AND datname = 'custom-db';",
        )
        self.assertGreater(int(connections), 0)
        # A failed JDBC connection must fail the task, without exposing passwords.
        with self.assertRaises(subprocess.CalledProcessError) as error:
            self.configure(GALAXY_PASSWORD='invalid-database-password')
        self.assertNotIn('invalid-database-password', error.exception.stderr)
        self.assertIn('GeoServer REST HTTP', error.exception.stderr)
        self.assertIn('connection verified', self.configure())

    def test_reject_invalid_names_and_administrator_credentials(self):
        for settings in (
            {'GEOSERVER_WORKSPACE': '../invalid'},
            {'GEOSERVER_ADMIN_PASSWORD': 'invalid-admin-password',
             'GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD': 'invalid-bootstrap-password'},
        ):
            with self.subTest(settings=list(settings)):
                with self.assertRaises(subprocess.CalledProcessError) as error:
                    self.configure(**settings)
                for secret in settings.values():
                    self.assertNotIn(secret, error.exception.stderr)

    def test_disabled_task_and_absent_local_postgres(self):
        self.assertEqual(self.configure(GEOSERVER_POSTGIS_ENABLED='false'), '')
        result = docker(
            'run', '--rm', '--network', 'none',
            '-v', f'{DOCKER_DIR / "geoserver/ConfigurePostgis.java"}:/opt/galaxy/ConfigurePostgis.java:ro',
            '--entrypoint', 'java', IMAGE, '/opt/galaxy/ConfigurePostgis.java',
        )
        self.assertIn('local postgres service is absent', result)


if __name__ == '__main__':
    unittest.main()
