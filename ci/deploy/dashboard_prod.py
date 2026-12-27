"""The Crop dashboards on prod (ATI): images promoted by digest from `main` of their repositories, checked end to end.

Two components, one pin each, both delivered only by the gated operator job (prod-dry-run / prod-deploy on main,
ci/pipelines/prod.groovy -> ci/deploy/deploy-prod.sh):

  api  ci/deploy/dashboard-api-prod.json   dashboardApi of the registry chart (release cropsown-registry). ATI already
       enables it, with the image the pinned chart packages. promoted=false keeps that image; promoted=true replaces
       it with eoan/cropsown-registry/dashboard-api:main-<commit12> from cropsown-registry-dashboard-api main.
  ui   ci/deploy/dashboard-ui-prod.json    its own release cropsown-registry-dashboard, from the chart staging runs
       (oan-helm repository/cropsown-registry-dashboard-<version>.tgz, by commit URL and sha256). promoted=false
       delivers nothing; promoted=true installs or upgrades it with eoan/cropsown-registry/dashboard-ui:main-<commit12>
       from oan_cropsown_dashboard main. It needs the promoted API, whose main it was tested against on staging.

ci/dashboard/promote-main.sh writes a promoted pin after it has proved that the image is the one UAT (staging) runs,
by digest; that its org.opencontainers.image.revision commit has the git tree of the repository's main head (main
changes only by a staging -> main merge commit, held by that repository's ci/check_promotion.sh); and that ECR holds the
same digest under the immutable main-<commit12> tag (copied, never rebuilt).

  python3 ci/deploy/dashboard_prod.py <api|ui> check | promoted | chart
  python3 ci/deploy/dashboard_prod.py <api|ui> values <out.yaml>
  python3 ci/deploy/dashboard_prod.py <api|ui> check-render <render.yaml>
  python3 ci/deploy/dashboard_prod.py <api|ui> check-live <deployment.json|-> <pods.json>
  python3 ci/deploy/dashboard_prod.py <api|ui> write-pin --registry R --digest D --main-commit C --main-tree T \
          --built-from B --uat-image I
"""
import argparse
import datetime
import json
from pathlib import Path
import re
import sys

import yaml

HERE = Path(__file__).resolve().parent
ORG = 'https://github.com/Centre-for-Open-Societal-Systems/'
COMPONENTS = {
    'api': {
        'pin': HERE / 'dashboard-api-prod.json',
        'component': 'cropsown-registry-dashboard-api',
        'source': ORG + 'cropsown-registry-dashboard-api.git',
        'image': 'eoan/cropsown-registry/dashboard-api',
        'deployment': 'cropsown-registry-dashboard-api',
        'container': 'dashboard-api',
        'pods': 'app.kubernetes.io/instance=cropsown-registry,app.kubernetes.io/component=dashboard-api',
    },
    'ui': {
        'pin': HERE / 'dashboard-ui-prod.json',
        'component': 'cropsown-registry-dashboard-ui',
        'source': ORG + 'oan_cropsown_dashboard.git',
        'image': 'eoan/cropsown-registry/dashboard-ui',
        'deployment': 'cropsown-registry-dashboard',
        'container': 'dashboard',
        'pods': 'app.kubernetes.io/name=cropsown-registry-dashboard,app.kubernetes.io/instance=cropsown-registry-dashboard',
    },
}
BRANCH = 'main'
NAMESPACE = 'crop'
SHA = re.compile(r'[0-9a-f]{40}')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')
REGISTRY = re.compile(r'\d{12}\.dkr\.ecr\.ap-south-1\.amazonaws\.com')
UAT_IMAGE = re.compile(r'\d{12}\.dkr\.ecr\.ap-south-1\.amazonaws\.com/[a-z0-9/-]+@sha256:[0-9a-f]{64}')
CHART_URL = re.compile(r'https://raw\.githubusercontent\.com/Centre-for-Open-Societal-Systems/oan-helm/[0-9a-f]{40}'
                       r'/repository/cropsown-registry-dashboard-(\d+\.\d+\.\d+)\.tgz')
HOST = re.compile(r'[a-z0-9-]+-oan\.ati\.gov\.et')
GATEWAY = 'istio-system/oan'
# ATI's trust for the Crop dashboard API (oan-helm environments/ati/values/crop.yaml, dashboardApi.auth), as rendered.
API_AUTH = {
    'AUTH_ENABLED': re.compile(r'true'),
    'AUTH_ISSUER': re.compile(r'https://keycloak-oan\.ati\.gov\.et/realms/staff'),
    'AUTH_IAM_URL': re.compile(r'https://staff-iam-oan\.ati\.gov\.et'),
    'AUTH_AUDIENCE': re.compile(r'cropsown-registry-dashboard-api'),
    'AUTH_ROLE': re.compile(r'charts:read'),
}
UI_ENV = {
    'PUBLIC_URL': re.compile(r'https://' + HOST.pattern),
    'IAM_URL': re.compile(r'https://staff-iam-oan\.ati\.gov\.et'),
    'COOKIE_DOMAIN': re.compile(r'\.ati\.gov\.et'),
    'AUTH_ENABLED': re.compile(r'true'),
    'DASHBOARD_API_AUTH': re.compile(r'client-credentials'),
    'DASHBOARD_API_URL': re.compile(r'http://cropsown-registry-dashboard-api'),
}
PROVENANCE = {'image', 'sourceCommit', 'sourceTree', 'builtFrom', 'promotedFrom'}


class PinError(ValueError):
    pass


def load(kind, path=None):
    return validate(kind, json.loads(Path(path or COMPONENTS[kind]['pin']).read_text(encoding='utf-8')))


def validate(kind, pin):
    """A pin names its repository's main; the UI's also its chart. Promoted: one digest-pinned image with provenance."""
    c = COMPONENTS[kind]
    if pin.get('component') != c['component'] or pin.get('sourceRepository') != c['source'] or pin.get('sourceBranch') != BRANCH:
        raise PinError('The prod %s pin must name %s, branch %s' % (kind, c['source'], BRANCH))
    if kind == 'ui':
        chart = pin.get('chart') or {}
        url = CHART_URL.fullmatch(str(chart.get('url', '')))
        if (set(chart) != {'name', 'version', 'url', 'sha256'} or chart['name'] != 'cropsown-registry-dashboard'
                or not url or url.group(1) != chart['version'] or not re.fullmatch(r'[0-9a-f]{64}', str(chart['sha256']))):
            raise PinError('chart needs name cropsown-registry-dashboard, version, an oan-helm URL at a full commit '
                           'for that version, and sha256')
    elif 'chart' in pin:
        raise PinError('The dashboard API comes with the registry chart: its pin names no chart')
    if pin.get('promoted') is False:
        if PROVENANCE & set(pin):
            raise PinError('A pin that is not promoted carries no image or provenance; found %s'
                           % ', '.join(sorted(PROVENANCE & set(pin))))
        return pin
    if pin.get('promoted') is not True:
        raise PinError('promoted must be true or false')
    for field in ('sourceCommit', 'sourceTree', 'builtFrom'):
        if not SHA.fullmatch(str(pin.get(field, ''))):
            raise PinError('%s must be a full 40-character commit or tree id' % field)
    image = pin.get('image') or {}
    if set(image) != {'repository', 'tag', 'digest'}:
        raise PinError('image needs exactly repository, tag and digest')
    registry, _, path = str(image['repository']).partition('/')
    if not REGISTRY.fullmatch(registry) or path != c['image']:
        raise PinError('image.repository must be <account>.dkr.ecr.ap-south-1.amazonaws.com/' + c['image'])
    if image['tag'] != 'main-' + pin['sourceCommit'][:12]:
        raise PinError('image.tag must be main-<first 12 characters of sourceCommit>')
    if not DIGEST.fullmatch(str(image['digest'])):
        raise PinError('image.digest must be sha256:<64 hex>')
    promoted = pin.get('promotedFrom') or {}
    if promoted.get('environment') != 'staging' or not UAT_IMAGE.fullmatch(str(promoted.get('image', ''))):
        raise PinError('promotedFrom must record the staging image, as <repository>@sha256:<digest>')
    if promoted['image'].rpartition('@')[2] != image['digest']:
        raise PinError('The promoted image must have the digest UAT runs: promotion copies, it never rebuilds')
    return pin


def require_pair(api, ui):
    """The UI reads only the dashboard API: no promoted UI on prod without the promoted API."""
    if ui['promoted'] and not api['promoted']:
        raise PinError('The dashboard UI needs the promoted dashboard API: promote ci/deploy/dashboard-api-prod.json first')


def image_ref(kind, pin):
    """How the chart renders it: the registry chart as repository@digest, the UI chart as repository:tag@digest."""
    image = pin['image']
    if kind == 'api':
        return '%s@%s' % (image['repository'], image['digest'])
    return '%s:%s@%s' % (image['repository'], image['tag'], image['digest'])


def values(kind, pin):
    if not pin['promoted']:
        raise PinError('The %s pin is not promoted: there is no layer to apply' % kind)
    image = pin['image']
    if kind == 'api':
        return {'dashboardApi': {'image': {'repository': image['repository'], 'tag': image['tag'],
                                           'digest': image['digest']}}}
    return {'image': {'repository': image['repository'], 'tag': '%s@%s' % (image['tag'], image['digest'])}}


def _documents(text):
    return [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]


def _named(documents, kind, name):
    return [d for d in documents if d.get('kind') == kind and (d.get('metadata') or {}).get('name') == name]


def _env(container):
    return {item.get('name'): item.get('value') for item in container.get('env') or []}


def _containers(document):
    spec = (((document.get('spec') or {}).get('template') or {}).get('spec') or {})
    return (spec.get('initContainers') or []) + (spec.get('containers') or [])


def _check_env(env, expected):
    for name, pattern in expected.items():
        if not isinstance(env.get(name), str) or not pattern.fullmatch(env[name]):
            raise PinError('%s renders as %r, not the prod setting' % (name, env.get(name)))


def check_render(kind, pin, text):
    c = COMPONENTS[kind]
    documents = _documents(text)
    deployments = _named(documents, 'Deployment', c['deployment'])
    if len(deployments) != 1:
        raise PinError('Expected one Deployment %s in the render, found %d' % (c['deployment'], len(deployments)))
    containers = deployments[0]['spec']['template']['spec']['containers']
    if [x.get('name') for x in containers] != [c['container']]:
        raise PinError('Deployment %s must have the single container %s' % (c['deployment'], c['container']))
    image = containers[0].get('image')
    if kind == 'api':
        # ATI enables the API; a pin that is not promoted keeps the image the pinned chart packages.
        if pin['promoted'] and image != image_ref(kind, pin):
            raise PinError('Rendered image %r is not the pinned %r' % (image, image_ref(kind, pin)))
        env = _env(containers[0])
        if sorted(k for k in env if k.startswith('AUTH_')) != sorted(API_AUTH):
            raise PinError('Rendered auth settings differ from ATI\'s: %s' % sorted(k for k in env if k.startswith('AUTH_')))
        _check_env(env, API_AUTH)
        if _named(documents, 'VirtualService', c['deployment']):
            raise PinError('The dashboard API must not be routed: its only client is the in-cluster dashboard UI')
        services = _named(documents, 'Service', c['deployment'])
        if len(services) != 1 or services[0]['spec'].get('type', 'ClusterIP') != 'ClusterIP':
            raise PinError('Expected one ClusterIP Service ' + c['deployment'])
        return 'dashboard API renders %s with ATI auth, ClusterIP only' % image
    if not pin['promoted']:
        raise PinError('The UI pin is not promoted: there is nothing to render')
    # With ATI's ecr-creds (no ECR refresh jobs), every container of the release runs the dashboard image.
    for document in documents:
        for container in _containers(document):
            if container.get('image') != image_ref(kind, pin):
                raise PinError('%s %s runs %r, not the pinned %r' % (document['kind'], document['metadata']['name'],
                                                                      container.get('image'), image_ref(kind, pin)))
    _check_env(_env(containers[0]), UI_ENV)
    for document in documents:
        if document.get('kind') == 'Job':
            for container in _containers(document):
                if (_env(container).get('GRANT_USERS') or '').strip():
                    raise PinError('Prod grants the dashboard role to no one on deploy (iamSetup.grantUsers)')
    if [d for d in documents if d.get('kind') in ('Gateway', 'CronJob')]:
        raise PinError("Prod uses ATI's Gateway and ecr-creds: the release must create no Gateway or ECR CronJob")
    routes = [d for d in documents if d.get('kind') == 'VirtualService']
    if (len(routes) != 1 or routes[0]['spec'].get('gateways') != [GATEWAY]
            or not routes[0]['spec'].get('hosts') or not all(HOST.fullmatch(h) for h in routes[0]['spec']['hosts'])):
        raise PinError('Expected one VirtualService on %s for a <name>-oan.ati.gov.et host' % GATEWAY)
    return 'dashboard UI renders %s on %s' % (image_ref(kind, pin), routes[0]['spec']['hosts'][0])


def check_live(kind, pin, deployment, pods):
    c = COMPONENTS[kind]
    if not pin['promoted']:
        return 'no promoted %s image on prod (promoted=false): nothing to compare' % kind
    if not deployment:
        raise PinError('Prod has no Deployment ' + c['deployment'])
    images = [x.get('image') for x in deployment['spec']['template']['spec']['containers'] if x.get('name') == c['container']]
    if images != [image_ref(kind, pin)]:
        raise PinError('Prod Deployment %s runs %r, not the pinned %r' % (c['deployment'], images, image_ref(kind, pin)))
    status = deployment.get('status') or {}
    wanted = deployment['spec'].get('replicas', 1)
    if status.get('updatedReplicas') != wanted or status.get('readyReplicas') != wanted:
        raise PinError('Rollout incomplete: %s of %s replicas updated and ready' % (status.get('readyReplicas'), wanted))
    running = [x for p in pods.get('items', []) if not (p.get('metadata') or {}).get('deletionTimestamp')
               for x in (p.get('status') or {}).get('containerStatuses') or [] if x.get('name') == c['container']]
    if len(running) != wanted:
        raise PinError('Expected %d running %s containers, found %d' % (wanted, c['container'], len(running)))
    for container in running:
        if not str(container.get('imageID', '')).endswith('@' + pin['image']['digest']) or not container.get('ready'):
            raise PinError('A pod runs %r (ready=%s), not the pinned digest' % (container.get('imageID'), container.get('ready')))
    return 'prod runs %s on %d ready pod(s)' % (pin['image']['digest'], wanted)


def write_pin(kind, registry, digest, main_commit, main_tree, built_from, uat_image, now=None, base=None):
    base = base or load(kind)
    pin = {key: base[key] for key in ('component', 'sourceRepository', 'sourceBranch', 'chart') if key in base}
    pin.update({
        'promoted': True,
        'sourceCommit': main_commit,
        'sourceTree': main_tree,
        'builtFrom': built_from,
        'image': {'repository': registry + '/' + COMPONENTS[kind]['image'], 'tag': 'main-' + main_commit[:12],
                  'digest': digest},
        'promotedFrom': {
            'environment': 'staging',
            'image': uat_image,
            'observedAt': (now or datetime.datetime.now(datetime.timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ'),
        },
    })
    return validate(kind, pin)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kind', choices=sorted(COMPONENTS))
    parser.add_argument('--pin', type=Path)
    commands = parser.add_subparsers(dest='command', required=True)
    for name in ('check', 'promoted', 'chart', 'labels'):
        commands.add_parser(name)
    commands.add_parser('values').add_argument('output', type=Path)
    commands.add_parser('check-render').add_argument('render', type=Path)
    live = commands.add_parser('check-live')
    live.add_argument('deployment', help='kubectl get deployment -o json output, or - when it is absent')
    live.add_argument('pods', type=Path)
    write = commands.add_parser('write-pin')
    for name in ('registry', 'digest', 'main-commit', 'main-tree', 'built-from', 'uat-image'):
        write.add_argument('--' + name, required=True)
    args = parser.parse_args(argv)
    kind = args.kind
    try:
        if args.command == 'write-pin':
            print(json.dumps(write_pin(kind, args.registry, args.digest, args.main_commit, args.main_tree,
                                       args.built_from, args.uat_image), indent=2))
            return 0
        if args.command == 'labels':   # the pod selector, for kubectl -l
            print(COMPONENTS[kind]['pods'])
            return 0
        pin = load(kind, args.pin)
        if args.command == 'check':
            require_pair(load('api') if kind == 'ui' else pin, pin if kind == 'ui' else load('ui'))
            print('PASS: ' + ('%s from %s@%s' % (image_ref(kind, pin), BRANCH, pin['sourceCommit'][:12])
                              if pin['promoted'] else '%s not promoted (promoted=false)' % kind))
        elif args.command == 'promoted':
            print(str(pin['promoted']).lower())
        elif args.command == 'chart':
            if kind != 'ui':
                raise PinError('only the UI pin names a chart')
            print('%s %s %s' % (pin['chart']['url'], pin['chart']['sha256'], pin['chart']['version']))
        elif args.command == 'values':
            args.output.write_text(yaml.safe_dump(values(kind, pin), sort_keys=False), encoding='utf-8')
        elif args.command == 'check-render':
            print('PASS: ' + check_render(kind, pin, args.render.read_text(encoding='utf-8')))
        elif args.command == 'check-live':
            deployment = None if args.deployment == '-' else json.loads(Path(args.deployment).read_text(encoding='utf-8'))
            print('PASS: ' + check_live(kind, pin, deployment, json.loads(args.pods.read_text(encoding='utf-8'))))
    except PinError as error:
        print('STOP: %s' % error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
