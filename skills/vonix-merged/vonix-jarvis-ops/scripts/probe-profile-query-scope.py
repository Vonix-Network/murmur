"""Synthetic native profile-query probe. Invoke only as a separate Python process."""
import contextlib
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch


def main():
    scratch = os.environ['TMPDIR']
    path = os.environ.get('PATH', '')
    with tempfile.TemporaryDirectory(prefix='jarvis-routing-proof-', dir=scratch) as tmp:
        home = Path(tmp)
        (home / '.hermes/profiles/jarvis').mkdir(parents=True)
        os.environ.clear()
        os.environ.update(
            HOME=str(home), HERMES_HOME=str(home / '.hermes/profiles/jarvis'),
            TMPDIR=scratch, PATH=path, PYTHONDONTWRITEBYTECODE='1',
        )
        from hermes_cli.web_server_plugin_profiles import plugin_request_scope
        switches = []

        @contextlib.contextmanager
        def synthetic_scope(profile):
            switches.append(profile)
            yield

        with patch(
            'hermes_cli.web_server_profiles._is_current_profile',
            side_effect=lambda profile: profile in (None, 'jarvis'),
        ), patch(
            'hermes_cli.web_server_profiles._config_profile_scope',
            side_effect=synthetic_scope,
        ):
            with plugin_request_scope({'query_string': b'limit=60&profile=oro'}):
                pass
            assert switches == ['oro'], 'negative control did not reproduce native host switch'
            old = list(switches)
            switches.clear()
            with plugin_request_scope({'query_string': b'limit=60&sessionProfile=oro'}):
                pass
            assert switches == [], 'fixed session target still changed native plugin host'
        print(json.dumps({
            'status': 'PASS', 'synthetic_only': True,
            'native_function': 'plugin_request_scope',
            'old_query_switches_plugin_host': old,
            'new_query_leaves_plugin_host_unchanged': True,
            'live_session_reads': 0, 'effects': 'NONE',
        }, indent=2))


if __name__ == '__main__':
    main()
