---
title: "How to Run AWS lambda as cron in AWS - IaC with terraform"
description: "Run an AWS Lambda function as a cron job using Terraform, wiring a CloudWatch Events rule with a cron schedule expression to trigger the function on a schedule."
date: 2024-10-10T09:33:49+03:00
author: Eutychus Towett
type: post
url: /how-to-run-aws-lambda-as-cron-in-aws-iac-with-terraform/
categories:
  - Terraform
  - AWS
tags:
  - aws
  - lambda
  - terraform
---

If you are an AWS user, you probably know that AWS Lambda is a great way to run code on the cloud. Sometimes you might have scripts that you want to run on a schedule, and AWS Lambda is the perfect tool for that.

Related content:

- [Run Crons with Lambda in AWS and EventBridge](/how-to-setup-and-run-aws-lambda-as-crons-with-eventsbridge/)

In this post, I will show you how to run AWS Lambda functions as cron jobs.

## The lambda function

I have a simple javascript lambda that alerts me when no user signed up in the past hour. It is meant to run hourly.
The function connects to a mongodb database named `citizix`, then runs a mongo query to count records created in the past hour in the `users` schema.

I then check if no records exist I use a make hook to send slack alert.

Create the project dir

```sh
mkdir user-checks

cd user-checks
```

Initialize empty node project

```sh
npm init -y
```

Install mongodb package

```sh
npm install mongodb
```

Create an `index.js` file

```js
const { MongoClient } = require("mongodb");

const uri = process.env.MONGODB_URI;
const dbName = "citizix";
const collectionName = "users";

exports.handler = async (event) => {
  const client = new MongoClient(uri);

  try {
    await client.connect();

    const database = client.db(dbName);
    const collection = database.collection(collectionName);

    const oneHourAgo = new Date(Date.now() - 1000 * 60 * 60);
    const query = { createdAt: { $gt: oneHourAgo } };

    const count = await collection.countDocuments(query);

    if (count === 0) {
      const payload = {
        type: "user-signups-check",
        data: {
          message: "Alert: No users signed up in the past hour.",
        },
      };

      await fetch(
        "https://hook.us1.make.com/REDACTED",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(payload),
        }
      );
    } else {
      console.log(`Found ${count} user signups in the past hour.`);
    }
  } catch (error) {
    console.error("Error checking user signups:", error);
    throw new Error("Error checking signups");
  } finally {
    await client.close();
  }
};
```

## Creating AWS Lambda using terraform

Create a terraform directory

```sh
mkdir tf
```

Then we need to zip our index file and node dependencies into terraform dir so we can use it to create our lambda function.

```sh
zip -r tf/code.zip index.js node_modules
```

We can also create our env variable as a secret so we don't expose

```sh
aws secretsmanager create-secret \
    --region=us-west-2 \
        --secret-id production-mongodb \
        --secret-string '{
  "MONGO_URI": "mongodb+srv://user:secretP4ss@mongo-host.url"
}'
```

We can then create a terraform code to create our terragrunt

```tf
provider "aws" {
  region = "us-west-2"
}

resource "aws_iam_role_policy" "policy" {
  name   = "lambda_vpc_policy"
  role   = aws_iam_role.role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "ec2:CreateNetworkInterface",
          "ec2:DescribeNetworkInterfaces",
          "ec2:DeleteNetworkInterface",
          "ec2:DescribeSubnets",
          "ec2:AssignPrivateIpAddresses",
          "ec2:UnassignPrivateIpAddresses"
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role" "role" {
  name = "checkUserSignup"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
        Effect = "Allow"
        Sid    = ""
      },
    ]
  })
}

resource "aws_iam_policy_attachment" "attachment" {
  name       = "checkUserSignupAttachment"
  roles      = [aws_iam_role.role.name]
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

data "aws_secretsmanager_secret" "production_mongodb" {
  name = "production-mongodb"
}

data "aws_secretsmanager_secret_version" "production_mongodb_version" {
  secret_id = data.aws_secretsmanager_secret.production_mongodb.id
}

locals {
  secret_value = jsondecode(data.aws_secretsmanager_secret_version.production_mongodb_version.secret_string)
}

resource "aws_lambda_function" "function" {
  function_name = "checkUserSignups"
  role          = aws_iam_role.role.arn
  handler       = "index.handler"
  runtime       = "nodejs18.x"
  timeout       = 60

  filename         = "code.zip"
  source_code_hash = filebase64sha256("code.zip")

  vpc_config {
    subnet_ids         = ["subnet-xxxxx", "subnet-xxxx"]
    security_group_ids = ["sg-xxxx"]
  }

  environment {
    variables = {
      MONGODB_URI = local.secret_value["MONGO_URI"]
    }
  }
}
```

Next we run the lambda periodically. We do this using cloudwatch event rule

```tf
resource "aws_cloudwatch_event_rule" "every_hour" {
  name                = "checkUserSignupHourlyCheck"
  schedule_expression = "cron(0 * * * ? *)"
}

resource "aws_cloudwatch_event_target" "lambda_target" {
  rule      = aws_cloudwatch_event_rule.every_hour.name
  target_id = "checkUserSignup"
  arn       = aws_lambda_function.function.arn
}

resource "aws_lambda_permission" "allow_cloudwatch" {
  statement_id  = "AllowCheckUserSignupExecutionFromCloudWatch"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.function.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.every_hour.arn
}
```

## Creating AWS resources

One you have the code in place

```sh
terraform plan
```

Apply

```sh
terraform apply
```
