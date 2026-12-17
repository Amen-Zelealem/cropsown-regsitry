// The staging branch builds nothing. A merge into staging promotes the chart that develop built from this source tree
// (the same image digests, under an rc version), deploys it and publishes it. See scripts/ci/deliver_staging.sh of oan-helm.
// The build fails if develop never built this tree: staging only runs what New Dev ran first.
// The connector release follows the registry in a second stage, with the connector images of that same develop build,
// and the dashboard UI release in a third, from oan-helm.
def call() {
    pipeline {
        agent { label 'oan-ci-deploy' }
        options {
            timestamps()
            disableConcurrentBuilds()
            buildDiscarder(logRotator(numToKeepStr: '30'))
            timeout(time: 60, unit: 'MINUTES')
        }
        parameters {
            booleanParam(name: 'LOAD_SAMPLE_DATA', defaultValue: false,
                description: 'Load the sample records (db-seed hook) during this staging deploy. Leave off for a clean registry.')
            booleanParam(name: 'FRESH_INSTALL', defaultValue: false,
                description: 'Start Crop staging on empty databases. The old ones are renamed, not dropped. Needed after a change no upgrade can apply.')
        }
        stages {
            stage('Checks green') {
                // Nothing reaches staging unless every GitHub check of this commit passed (ci/deploy/require-green-checks.sh).
                when { allOf { branch 'staging'; not { changeRequest() } } }
                steps {
                    checkout scm
                    withCredentials([usernamePassword(credentialsId: 'oan-helm-fork-token', usernameVariable: 'GH_USER', passwordVariable: 'GH_TOKEN')]) {
                        sh 'bash ci/deploy/require-green-checks.sh Centre-for-Open-Societal-Systems/cropsown-regsitry "$(git rev-parse --verify HEAD)"'
                    }
                }
            }
            stage('Promote and deploy') {
                when { allOf { branch 'staging'; not { changeRequest() } } }
                steps {
                    checkout scm
                    withCredentials([
                        file(credentialsId: 'staging-rke2-kubeconfig', variable: 'KUBECONFIG'),
                        [$class: 'AmazonWebServicesCredentialsBinding', credentialsId: 'aws-ecr-creds'],
                        usernamePassword(credentialsId: 'oan-helm-fork-token', usernameVariable: 'GH_USER', passwordVariable: 'GH_TOKEN')
                    ]) {
                        sh '''
                          set -eu
                          sample=''
                          if [ "${LOAD_SAMPLE_DATA:-false}" = true ]; then sample='--set registry.dbSeed.loadSampleData=true'; fi
                          rm -rf .oan-helm
                          git clone --quiet --depth 1 --filter=blob:none --sparse \\
                            https://github.com/Centre-for-Open-Societal-Systems/oan-helm.git .oan-helm
                          git -C .oan-helm sparse-checkout set scripts/ci environments/staging/values
                          if [ "${FRESH_INSTALL:-false}" = true ]; then
                            # Nothing is removed unless this source tree can be promoted.
                            DRY_RUN=1 python3 .oan-helm/scripts/ci/promote_chart.py --chart openg2p-cropsown-registry --release cropsown-registry \\
                              --namespace crop --overlay environments/staging/values/cropsown.yaml --output fresh-check
                            bash ci/deploy/fresh-install-staging.sh
                          fi
                          bash .oan-helm/scripts/ci/deliver_staging.sh openg2p-cropsown-registry cropsown-registry crop cropsown.yaml $sample
                        '''
                    }
                }
            }
            stage('Upgrade connector') {
                // After the registry is promoted and deployed: the cropsown-connector release goes to the registry-connector
                // images of the same develop build, by digest. See ci/deploy/upgrade-crop-connector-staging.sh. Helm only; --atomic restores the
                // previous revision if the rollout or the definitions hook fails.
                when { allOf { branch 'staging'; not { changeRequest() } } }
                steps {
                    withCredentials([
                        file(credentialsId: 'staging-rke2-kubeconfig', variable: 'KUBECONFIG'),
                        [$class: 'AmazonWebServicesCredentialsBinding', credentialsId: 'aws-ecr-creds']
                    ]) {
                        sh 'bash ci/deploy/upgrade-crop-connector-staging.sh'
                    }
                }
            }
            stage('Deliver dashboard') {
                // The cropsown-registry-dashboard release (the dashboard UI; its dashboard-api comes with the registry chart),
                // from oan-helm: chart repository/cropsown-registry-dashboard-0.1.2.tgz with
                // environments/staging/values/cropsown-dashboard.yaml, the release scripts/ci/deliver_staging_dashboards.sh
                // installs. The chart generates its Keycloak client secret, registers the client and the staff-portal tile
                // (IAM setup hook) and refreshes its own ECR pull secret, so nothing is set by hand. --atomic restores the
                // previous revision when the upgrade fails; a failed first install is removed.
                when { allOf { branch 'staging'; not { changeRequest() } } }
                steps {
                    withCredentials([file(credentialsId: 'staging-rke2-kubeconfig', variable: 'KUBECONFIG')]) {
                        sh '''
                          set -eu
                          rm -rf .oan-helm-dashboard
                          git clone --quiet --depth 1 --filter=blob:none --sparse \\
                            https://github.com/Centre-for-Open-Societal-Systems/oan-helm.git .oan-helm-dashboard
                          git -C .oan-helm-dashboard sparse-checkout set --no-cone \\
                            /repository/cropsown-registry-dashboard-0.1.2.tgz /environments/staging/values/cropsown-dashboard.yaml
                          helm upgrade --install cropsown-registry-dashboard \\
                            .oan-helm-dashboard/repository/cropsown-registry-dashboard-0.1.2.tgz --namespace crop \\
                            --values .oan-helm-dashboard/environments/staging/values/cropsown-dashboard.yaml \\
                            --reset-values --atomic --wait --timeout 10m
                          helm status cropsown-registry-dashboard -n crop | sed -n '1,6p'
                        '''
                    }
                }
            }
        }
        post {
            failure {
            script {
                // Mail the DevOps list and the commit author; a controller without SMTP must not hide the failure.
                try {
                    def author = ''
                    try { author = sh(script: "git log -1 --pretty=format:'%ae'", returnStdout: true).trim() } catch (ignored) { author = '' }
                    def recipients = ['simretyibeltal@gmail.com', 'pavanns.ns@gmail.com']
                    if (author && !author.contains('noreply')) { recipients = [author] + recipients }
                    mail(
                        to: recipients.unique().join(', '),
                        subject: "Build FAILED: ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                        body: "Crop Sown Registry staging build or deploy failed.\n\nJob:     ${env.JOB_NAME}\nBranch:  ${env.BRANCH_NAME}\nBuild:   #${env.BUILD_NUMBER}\nURL:     ${env.BUILD_URL}\nConsole: ${env.BUILD_URL}console\n\nJenkins"
                    )
                } catch (err) {
                    echo "notification not sent: ${err.message}"
                }
            }
        }
        }
    }
}
return this
