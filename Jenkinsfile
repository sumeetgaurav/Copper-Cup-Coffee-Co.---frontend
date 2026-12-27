pipeline {
    agent any

    environment {
        DOCKERHUB_CREDENTIALS = credentials('dockerhub-credentials')
        FLASK_SECRET_KEY      = credentials('flask-secret-key')
        SMTP_USER             = credentials('smtp-user')
        SMTP_PASSWORD         = credentials('smtp-password')
        CONTACT_RECEIVER_EMAIL = "gauravsumeet@gmail.com"
        IMAGE_NAME            = "${DOCKERHUB_CREDENTIALS_USR}/coppercup-coffee"
        IMAGE_TAG             = "${env.BUILD_NUMBER}"
        EC2_HOST              = "ec2-user@YOUR_EC2_PUBLIC_IP"
        CONTAINER_NAME        = "coppercup-coffee"
        APP_PORT              = "8000"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build Docker Image') {
            steps {
                sh "docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:latest ."
            }
        }

        stage('Push to DockerHub') {
            steps {
                sh "echo ${DOCKERHUB_CREDENTIALS_PSW} | docker login -u ${DOCKERHUB_CREDENTIALS_USR} --password-stdin"
                sh "docker push ${IMAGE_NAME}:${IMAGE_TAG}"
                sh "docker push ${IMAGE_NAME}:latest"
            }
        }

        stage('Deploy to EC2') {
            steps {
                sshagent(credentials: ['ec2-ssh-key']) {
                    sh """
                        ssh -o StrictHostKeyChecking=no ${EC2_HOST} '
                            docker pull ${IMAGE_NAME}:latest &&
                            docker stop ${CONTAINER_NAME} || true &&
                            docker rm ${CONTAINER_NAME} || true &&
                            docker run -d --name ${CONTAINER_NAME} \
                                --restart unless-stopped \
                                -p 80:${APP_PORT} \
                                -e SECRET_KEY=${FLASK_SECRET_KEY} \
                                -e SMTP_USER=${SMTP_USER} \
                                -e SMTP_PASSWORD=${SMTP_PASSWORD} \
                                -e CONTACT_RECEIVER_EMAIL=${CONTACT_RECEIVER_EMAIL} \
                                ${IMAGE_NAME}:latest
                        '
                    """
                }
            }
        }
    }

    post {
        always {
            sh 'docker logout || true'
        }
        success {
            echo "Deployed ${IMAGE_NAME}:${IMAGE_TAG} to ${EC2_HOST}"
        }
        failure {
            echo 'Pipeline failed — check the stage logs above.'
        }
    }
}
