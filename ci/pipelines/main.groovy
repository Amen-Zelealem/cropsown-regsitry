// The main branch builds nothing. A merge into main promotes the chart that staging ran from this source tree to a
// release candidate: the same image digests get the tag <init.yaml version>-rc.<BUILD_NUMBER> in ECR (e.g. 1.0.23-rc.4),
// and the chart is packaged again under that version and published to repository/staging/ of oan-helm.
// See ci/release/promote_rc.py and scripts/ci/promote_chart.py of oan-helm.
// The build fails if staging never ran this tree: main only gets what staging ran first. Nothing is deployed here:
// UAT (ATI) moves to a release candidate by its pin in oan-helm environments/ati/, and prod by the operator job.
def call() {
    pipeline {
        agent { label 'oan-ci-deploy' }
        options {
            timestamps()
            disableConcurrentBuilds()
            buildDiscarder(logRotator(numToKeepStr: '30'))
            timeout(time: 45, unit: 'MINUTES')
        }
        stages {
            stage('Checks green') {
                // Nothing becomes a release candidate unless every GitHub check of this commit passed.
                when { allOf { branch 'main'; not { changeRequest() } } }
                steps {
                    checkout scm
                    withCredentials([usernamePassword(credentialsId: 'oan-helm-fork-token', usernameVariable: 'GH_USER', passwordVariable: 'GH_TOKEN')]) {
                        sh 'bash ci/deploy/require-green-checks.sh Centre-for-Open-Societal-Systems/cropsown-regsitry "$(git rev-parse --verify HEAD)"'
                    }
                }
            }
            stage('Promote release candidate') {
                // Adds the rc tag to the staging images in ECR and packages built-chart/<chart>-<version>.tgz.
                when { allOf { branch 'main'; not { changeRequest() } } }
                steps {
                    checkout scm
                    withCredentials([[$class: 'AmazonWebServicesCredentialsBinding', credentialsId: 'aws-ecr-creds']]) {
                        sh '''
                          set -eu
                          rm -rf .oan-helm built-chart
                          git clone --quiet --depth 1 --filter=blob:none --sparse \\
                            https://github.com/Centre-for-Open-Societal-Systems/oan-helm.git .oan-helm
                          git -C .oan-helm sparse-checkout set scripts/ci
                          python3 ci/release/promote_rc.py .oan-helm built-chart
                        '''
                    }
                    script {
                        env.RC_VERSION = sh(returnStdout: true, script: 'python3 ci/image_names.py tag rc "$BUILD_NUMBER"').trim()
                        currentBuild.description = "release candidate ${env.RC_VERSION}"
                    }
                    archiveArtifacts artifacts: 'built-chart/*.tgz', allowEmptyArchive: false
                }
            }
            stage('Publish release candidate') {
                // repository/staging/ of oan-helm. A rerun of the same commit finds it published already (exit 4).
                when { allOf { branch 'main'; not { changeRequest() } } }
                steps {
                    withCredentials([usernamePassword(credentialsId: 'oan-helm-fork-token', usernameVariable: 'GH_USER', passwordVariable: 'GH_TOKEN')]) {
                        sh '''
                          set -eu
                          status=0
                          python3 .oan-helm/scripts/ci/publish_chart.py built-chart/*.tgz || status=$?
                          case $status in
                            0|4) echo "published $(basename built-chart/*.tgz)" ;;
                            *) exit "$status" ;;
                          esac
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
                        body: "Crop Sown Registry release candidate (main) failed.\n\nJob:     ${env.JOB_NAME}\nBranch:  ${env.BRANCH_NAME}\nBuild:   #${env.BUILD_NUMBER}\nURL:     ${env.BUILD_URL}\nConsole: ${env.BUILD_URL}console\n\nJenkins"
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
