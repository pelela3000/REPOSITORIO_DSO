pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

    stages {
        stage('Build') {
            steps {
                echo 'ETAPA 1: BUILD'
                echo 'Verificando el codigo fuente'

                sh 'python3 -m py_compile hola.py'
            }
        }

        stage('Test') {
            steps {
                echo 'ETAPA 2: TEST'
                echo 'Ejecutando pruebas unitarias'

                sh 'python3 -m unittest discover -v'
            }
        }

        stage('Analyze') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner-DSO'
                    withSonarQubeEnv('SonarQube-DSO') {
                        sh "\"${scannerHome}/bin/sonar-scanner\""
                    }
                }
            }
        }

        stage('Security Test') {
            steps {
                withCredentials([string(
                    credentialsId: 'zap-ci-api-key',
                    variable: 'ZAP_API_KEY'
                )]) {
                    sh '''
                        set +x
                        zap_venv=$(mktemp -d)
                        trap 'rm -rf "$zap_venv"' EXIT

                        python3 -m venv "$zap_venv"
                        "$zap_venv/bin/python" -m pip install -r requirements.txt
                        "$zap_venv/bin/python" zap_pasivo.py
                    '''
                }

                archiveArtifacts artifacts: 'reportes-seguridad/zap-actividad322.html',
                                 fingerprint: true
            }
        }

        stage('Deploy') {
            steps {
                echo 'ETAPA 3: DEPLOY'
                echo 'Desplegando aplicacion de prueba'

                sh '''
                    mkdir -p despliegue
                    cp hola.py despliegue/
                    python3 despliegue/hola.py
                '''
            }
        }
    }

    post {
        success {
            echo 'PIPELINE COMPLETADO CORRECTAMENTE'
        }

        failure {
            echo 'ERROR EN LA EJECUCION DEL PIPELINE'
        }
    }
}
