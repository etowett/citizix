---
title: Docker as a build agent – Run Jenkins builds on Docker
description: "Run Jenkins builds on Docker containers: add the jenkins user to the docker group, install the Docker and Docker Pipeline plugins, then build in a Jenkinsfile."
author: Eutychus Towett
type: post
date: 2021-08-25T08:37:18+00:00
lastmod: 2026-07-27T17:13:30+00:00
url: /how-to-run-jenkins-builds-on-docker/
categories:
  - CICD
tags:
  - docker
  - jenkins
---
Jenkins normally run builds in the local machine. That means all the dependencies the build needs needs to be set up in the local machine. You can delegate these to other machines by setting up another host machine as jenkins slave.

Also check

- [How to Install and Use Docker Engine on Ubuntu 26.04 LTS](/how-to-install-and-use-docker-on-ubuntu-26-04/)
- [Getting Started With Docker Compose With Examples](/getting-started-with-docker-compose-with-examples/)
- [How to install and configure docker In Centos 8](/how-to-install-and-configure-docker-in-centos-8/ "Install docker Centos 8")
- [Jenkins – Adding and managing build agents – slaves](/jenkins-adding-and-managing-build-agents-slaves/)

You can, however use Docker containers to build the jobs. You can delegating the compile, test, package and deploy steps to a Docker container meaning you wont need to set up the host with build tools such as npm or gradle.

You use preconfigured Docker images that contain all the build tools you want.

## Adding Jenkins user to docker group

If running in the OS:

```sh
sudo usermod -aG docker jenkins
```

## Install required plugins

Install these two plugins:

- docker-plugin ([Docker](https://plugins.jenkins.io/docker-plugin/))
- docker-workflow ([Docker Pipeline](https://plugins.jenkins.io/docker-workflow/))

## Reference Docker images in your Jenkinsfile

Simple job

```groovy
pipeline {
    agent { docker { image 'maven:latest' } }
    stages {
        stage('log version info') {
            steps {
                sh 'mvn --version'
                sh 'mvn clean install'
            }
        }
    }
}
```

When this pipeline runs, the Jenkins build happens on a Docker container. The `maven:latest` image is downloaded if it doesn’t exist locally then a container is created from it where the `mvn` commands will be run. if any artifacts are created, the Jenkins Docker build places these in the workspace in the local file system so they persist after the container is taken offline.

Another job

```groovy
pipeline {
    environment {
        registry = "username/app"
        registryCredential = 'docker-registry-creds'
        dockerImage = ''
    }

    agent any

    stages {
        stage('Cloning the project from git') {
            steps {
                git branch: 'main',
                    credentialsId: 'github-token-creds',
                    url: 'https://github.com/username/app.git'
            }
        }

        stage('Building our image') {
            steps {
                script {
                    dockerImage = docker.build registry + ":${BUILD_NUMBER}"
                }
            }
        }

        stage('Push our image to the registry') {
          steps {
                script {
                    docker.withRegistry( '', registryCredential ) {
                        dockerImage.push()
                    }
                }
            }
        }

        stage('Using an image to execute some commands') {
            steps {
                script {
                    docker.image('maven:3.8.1-jdk-11-slim').inside {
                        sh """
                            mvn -DskipTests=true install
                        """
                    }
                }
            }
        }

        stage('Cleaning up') {
            steps {
                sh "docker rmi ${registry}:${BUILD_NUMBER}"
            }
        }
    }
}
```
