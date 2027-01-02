"""Genera el plan sin red. --aplicar despliega y --programar añade la tarea semanal."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

PROJECT = 'retail-recompra-gcp'
REGION = 'us-central1'
JOB = 'recompra-auditoria'
FILES = ('Dockerfile', 'requirements_modelos.txt', 'pipeline.py', 'cargar_agregados.py')
ROOT = Path(__file__).resolve().parent


def plan(programar=False):
    runtime = f'retail-lector@{PROJECT}.iam.gserviceaccount.com'
    scheduler = f'retail-reloj@{PROJECT}.iam.gserviceaccount.com'
    image = f'{REGION}-docker.pkg.dev/{PROJECT}/retail/{JOB}:v1'
    region = f'--region={REGION}'
    yield ['builds', 'submit', '.', '--tag', image, region]
    yield ['run', 'jobs', 'deploy', JOB, region, '--image', image,
           '--service-account', runtime, '--cpu=2', '--memory=2Gi',
           '--tasks=1', '--max-retries=0', '--task-timeout=900s']
    yield ['run', 'jobs', 'execute', JOB, region, '--wait']
    if programar:
        yield ['run', 'jobs', 'add-iam-policy-binding', JOB, region,
               '--member=serviceAccount:' + scheduler, '--role=roles/run.invoker']
        uri = f'https://run.googleapis.com/v2/projects/{PROJECT}/locations/{REGION}/jobs/{JOB}:run'
        yield ['scheduler', 'jobs', 'create', 'http', JOB, '--location='+REGION,
               '--schedule=0 6 * * 1', '--time-zone=America/Lima', '--uri='+uri,
               '--http-method=POST', '--oauth-service-account-email='+scheduler,
               '--headers=Content-Type=application/json', '--message-body={}']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--aplicar', action='store_true')
    p.add_argument('--programar', action='store_true')
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        for name in FILES:
            shutil.copyfile(ROOT / name, Path(tmp) / name)
        if args.aplicar:
            enabled = subprocess.check_output(
                [shutil.which('gcloud.cmd') or shutil.which('gcloud') or 'gcloud', 'billing', 'projects', 'describe', PROJECT,
                 '--format=value(billingEnabled)'], text=True).strip()
            if enabled.lower() != 'true':
                raise SystemExit('Proyecto sin facturación activa. No se despliega.')
        for step in plan(args.programar):
            command = [shutil.which('gcloud.cmd') or shutil.which('gcloud') or 'gcloud', '--project='+PROJECT, *step]
            print(command, flush=True)
            if args.aplicar:
                subprocess.run(command, cwd=tmp, check=True)


if __name__ == '__main__':
    main()
