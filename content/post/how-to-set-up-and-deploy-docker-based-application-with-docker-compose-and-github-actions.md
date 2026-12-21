---
title: "Deploy a Docker Compose Application With GitHub Actions"
description: "Deploy a Docker-based application with Docker Compose and GitHub Actions: build and push images, tag by commit, and automate the CD pipeline to your server."
date: 2024-05-08T12:26:37+03:00
url: /how-to-set-up-and-deploy-docker-based-application-with-docker-compose-and-github-actions/
draft: true
categories:
  - Containers
  - CICD
tags:
  - docker
  - docker-compose
  - github-actions
---

This is the github actions

```yml
name: Deploy live marifrontend app using Argo

on:
  workflow_dispatch:
  push:
    branches:
      - master

concurrency:
  group: "${{ github.workflow }}-${{ github.head_ref || github.ref }}"
  cancel-in-progress: true

jobs:
  deploy-deploy-live-ui:
    name: Build and deploy live marifrontend
    runs-on: ubuntu-22.04

    steps:
      - name: Check out code
        uses: actions/checkout@v3

      - name: Declare docker tag variable
        id: vars
        shell: bash
        run: |
          GIT_HASH=$(git rev-parse --short "${GITHUB_SHA}")
          echo "##[set-output name=docker_tag;]$(echo ${GITHUB_REF##*/}-${GIT_HASH})"

      - name: Set up QEMU
        uses: docker/setup-qemu-action@v2

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2

      - name: Login to Docker Hub
        uses: docker/login-action@v2
        with:
          username: ${{ secrets.DOCKERHUB_USERNAME }}
          password: ${{ secrets.DOCKERHUB_TOKEN }}

      - name: Build and push ui
        uses: docker/build-push-action@v4
        with:
          push: true
          context: .
          file: Dockerfile
          tags: ektowett/marifrontend:${{ steps.vars.outputs.docker_tag }}
          build-args: API_URL=https://api.marikwamari.co.ke/api

      - name: Run commands to replace service
        uses: appleboy/ssh-action@master
        with:
          host: ${{ secrets.SERVER_IP }}
          username: ${{ secrets.SSH_USER }}
          port: 22
          key: ${{ secrets.SSH_KEY }}
          script_stop: true
          script: |
            cd /opt/dockge/stacks/marilive/
            sed -i "s/FRONTEND_TAG.*/FRONTEND_TAG=${{ steps.vars.outputs.docker_tag }}/g" .env
            docker-compose pull
            docker-compose up -d

      - name: Notify slack of deploy status
        uses: lazy-actions/slatify@master
        if: always()
        with:
          type: ${{ job.status }}
          job_name: "*marifrontend live build - ${{ steps.vars.outputs.docker_tag }}*"
          mention: "here"
          mention_if: "failure"
          channel: "#deploys"
          url: ${{ secrets.SLACK_WEBHOOK }}
```
