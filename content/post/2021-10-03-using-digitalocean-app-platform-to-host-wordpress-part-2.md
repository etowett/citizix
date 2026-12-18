---
title: Using DigitalOcean App Platform to host WordPress – Part 2
description: "Host WordPress on the DigitalOcean App Platform in part 2: finish setup, enable ImageMagick, mbstring, and exif PHP extensions via Composer to serve traffic."
author: Eutychus Towett
type: post
date: 2021-10-03T19:38:41+00:00
url: /using-digitalocean-app-platform-to-host-wordpress-part-2/
categories:
  - Cloud
tags:
  - digital-ocean
  - mysql
  - wordpress
---

In the first part, we managed to set up a Mysql 8 database using Digital Ocean Managed databases, then WordPress as a Digital Ocean app. If you do not have a digital ocean account, Use [this](https://m.do.co/c/f779a4b326ce) link to create an account and earn trial credits.

Checkout:

- [Using DigitalOcean App Platform to host WordPress - Part 1](/using-digitalocean-app-platform-to-host-wordpress-part-1/)

In this guide we are going to set up WordPress. If you didn't check the first part, you can find it [here](/using-digitalocean-app-platform-to-host-wordpress-part-1/).

We left WordPress initial configuration page:

Please fill in the details requested. After the setup is complete, you can log into the WordPress administration dashboard with the username and password entered in the previous step. You can now login to the admin portal with the username and password. When completed, you should see this success screen:

WordPress is now running in the Digital Ocean App Platform! Congratulations on gettng to this point.

## Processing Images

For WordPress thumbnail functionality to work, we need extra php extentions that are always installed on OS level. You can use either GD or ImageMagick. In this guide we are going with ImageMagick, it is more feature complete.

DO App Platform uses Composer to manage PHP extensions. You can install ImageMagick with the following command in the project:

```sh
composer require ext-imagick:* --ignore-platform-reqs
```

This will add the ImageMagick requirement in composer.json and DO App Platform will automatically enable ImageMagick for us.

You'll probably want to install the optional-but-recommended mbstring and exif PHP extensions with the following command:

```sh
composer require ext-mbstring:* ext-exif:* --ignore-platform-reqs
```

## Persisting Media and files

Digital ocean Apps are running as stateless containers. This means that the file system is ephimeral. If the app restarts for any reason all the data will be lost.
Every time we deploy the app, a restart happens so all data is lost. To fix this, we can use a plugin to upload our files to cloud storage like [DigitalOcean Spaces](https://www.digitalocean.com/products/spaces/).
The plugin [WP Offload Media Lite](https://wordpress.org/plugins/amazon-s3-and-cloudfront/) will be used to upload media to DigitalOcean Spaces.

To install the plugin, use the following command in the project:

```sh
composer require wpackagist-plugin/amazon-s3-and-cloudfront
```

Then push to updated `composer.json` and `composer.lock` to git. That should trigger a new deployment.

The next thing we want to do is create a new DigitalOcean space. Choose the region, give it unique name then select project and click Create Space.

Then create access keys that will be used to access the space by going to Spaces -> Manage Keys -> Generate New Token:

On the WordPress side, go to plugins, activate the WP Offload Media plugin and enter the access keys on the plugin options page:

Select the data center and enter the Space name.

Congratulations, now your files will be uploaded to Spaces and will persist between deployments. Just make sure to configure the CDN for the Spaces afterwards.

## Tweaking App configuration

Since we are using Nginx to serve traffic, it is possible to update its configuration.

The maximum file upload size is set to 2 megabytes. We could increase it to 200mb In nginx.conf in the root of our repo with this:

```ini
client_max_body_size 100M;
```

For PHP, we need to create a custom php.ini. We need to create a file called .user.ini in the document root of our repository. Add the following content:

```ini
post_max_size = 100M
upload_max_filesize = 100M
```

After the app has re-deployed itself, you will be able to upload a file up to 100 megabytes.

## Conclusion

Up to this point, we have managed to set up wordpress to process images and upload to Digital Ocean Spaces. Digital Ocean Apps is reasonably priced and scaling the servers horizontally and vertically is simple and its easy to work with.

Since the Digital Ocean App is a serverless platform please keep in mind that:

- If you need to install a theme, we probably also need to run some commands to build the theme, like `composer install`, `npm install`, or `webpack -p`, these will go in the build commands box in the DO apps configuration
- You could replace the WordPress Cron with a real Cron job. Since the DO App Platform doesn't support Cron, we could use a Docker container with cURL installed to call /wp-cron.php every minute.
