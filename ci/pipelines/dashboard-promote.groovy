// Operator actions dashboard-api-promote-main and dashboard-ui-promote-main, on main (ci/pipelines/operator.groovy,
// approval by 'admin'). Copies the dashboard image staging (UAT) runs to the immutable ECR tag
// eoan/cropsown-registry/dashboard-<api|ui>:main-<commit> when its repository's main holds exactly the code that image
// was built from, and proposes ci/deploy/dashboard-<api|ui>-prod.json (archived as promotion/dashboard-<kind>-prod.json).
// Nothing is built and no cluster changes: the staging cluster is only read. The proposed pin reaches prod only through
// reviewed pull requests to main, then the operator actions prod-dry-run and prod-deploy.
def call() {
    def kind = env.DASHBOARD_KIND
    if (!(kind in ['api', 'ui'])) {
        error("DASHBOARD_KIND must be api or ui, not ${kind}")
    }
    node('oan-ci-deploy') {
        timestamps {
            timeout(time: 20, unit: 'MINUTES') {
                stage("Promote dashboard ${kind} from main") {
                    checkout scm
                    dir('promotion') { deleteDir() }
                    withEnv(['AWS_REGION=ap-south-1', "DASHBOARD_KIND=${kind}"]) {
                        withCredentials([
                            file(credentialsId: 'staging-rke2-kubeconfig', variable: 'KUBECONFIG'),
                            [$class: 'AmazonWebServicesCredentialsBinding', credentialsId: 'aws-ecr-creds']
                        ]) {
                            sh '''
                              set -eu
                              set +x
                              account=$(aws sts get-caller-identity --query Account --output text)
                              case "$account" in *[!0-9]*|'') exit 1 ;; esac
                              test "${#account}" = 12
                              export ECR_REGISTRY="$account.dkr.ecr.$AWS_REGION.amazonaws.com"
                              bash ci/dashboard/promote-main.sh "$DASHBOARD_KIND"
                            '''
                        }
                    }
                    archiveArtifacts artifacts: "promotion/dashboard-${kind}-prod.json", fingerprint: true
                    currentBuild.description = "Dashboard ${kind} promoted from main: commit promotion/dashboard-${kind}-prod.json as ci/deploy/dashboard-${kind}-prod.json"
                }
            }
        }
    }
}
return this
