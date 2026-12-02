"""Environment URL and token for the research scripts (read-only calls to a Dataverse environment).

The environment is given as the first argument or in the FS_ENV_URL environment variable, for example
https://yourorg.crm.dynamics.com.  The token comes from the Azure CLI signed-in account (az login); set
AZ_SUBSCRIPTION to pin a subscription when you have several.
"""
import os, subprocess, sys

def env_url():
    url = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get('FS_ENV_URL', '')).strip().rstrip('/')
    if not url:
        sys.exit('Give the environment URL as the first argument or set FS_ENV_URL, e.g. https://yourorg.crm.dynamics.com')
    return url if url.startswith('http') else 'https://' + url

def token(env):
    cmd = ['az', 'account', 'get-access-token', '--resource', env]
    if os.environ.get('AZ_SUBSCRIPTION'):
        cmd += ['--subscription', os.environ['AZ_SUBSCRIPTION']]
    cmd += ['--query', 'accessToken', '-o', 'tsv']
    out = subprocess.run(cmd, capture_output=True, text=True, shell=(os.name == 'nt'))
    if out.returncode or not out.stdout.strip():
        sys.exit('Could not get a token from the Azure CLI (run: az login). ' + out.stderr[:200])
    return out.stdout.strip()
