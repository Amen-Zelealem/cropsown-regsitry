// One multibranch job; pull requests always use validation-only dev behavior.
// staging promotes develop's chart (ci/pipelines/staging.groovy); main promotes staging's chart to a release candidate
// (ci/pipelines/main.groovy); every other branch runs ci/pipelines/dev.groovy.
def delivery
node {
    checkout scm
    def environment = env.CHANGE_ID ? 'dev' : ([staging: 'staging', main: 'main'][env.BRANCH_NAME] ?: 'dev')
    delivery = load("ci/pipelines/${environment}.groovy")
}
delivery.call()
