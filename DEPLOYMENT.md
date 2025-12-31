# Deployment Process for Rep Applications

This document outlines the process for shipping and deploying the "rep applications" packaged by the analysis and packaging script.

## 1. Overview

The `main.py` script produces the following key artifacts, which are essential for deployment:

- **`dist/rep_applications.tar.gz`**: A compressed archive containing the application files, ready for transfer to the production environment.
- **`analysis_report.md`**: A human-readable report detailing the status and any found discrepancies for each application. This should be reviewed before deployment.
- **`metadata.db`**: An SQLite database containing the raw analysis data. This can be used for automated checks or deeper inspection.

The core principle of this deployment process is to **only deploy applications that have passed the analysis checks**.

## 2. Prerequisites

Before starting the deployment, ensure the target environment has the following:

- `tar` utility for extracting the archive.
- A web server (e.g., Nginx, Apache) or application server where the applications will run.
- Any other dependencies required by the specific applications themselves (e.g., Python, Node.js).

## 3. Deployment Steps

### Step 3.1: Review the Analysis Report

Before proceeding, carefully review the `analysis_report.md`. Identify which applications have a `status` of `ANALYZED` and have "None" listed in the `Discrepancies` column.

**Do not deploy applications with unresolved discrepancies.**

### Step 3.2: Transfer the Archive

Transfer the application archive to the target server. You can use tools like `scp` or `rsync`.

```bash
# Example using scp
scp dist/rep_applications.tar.gz user@your_server:/path/to/deployment/
```

### Step 3.3: Extract the Archive

On the target server, extract the contents of the archive. This will create a directory (e.g., `rep_apps`) containing all the application subdirectories.

```bash
# On the server
cd /path/to/deployment/
tar -xzvf rep_applications.tar.gz
```

### Step 3.4: Deploy Approved Applications

For each application that was approved in Step 3.1, copy its files from the extracted `rep_apps` directory to the final destination.

The exact command will depend on the nature of the application. For example, for a simple web application, you might copy the files to a directory served by Nginx.

```bash
# Example: Deploying 'app1' which passed analysis
# The source path is where the archive was extracted
SOURCE_DIR="/path/to/deployment/rep_apps"
# The destination is where the application runs
DEST_DIR="/var/www/my_app_service"

# Copy the files for the approved application
cp -r ${SOURCE_DIR}/app1/* ${DEST_DIR}/

# Restart the application service if necessary
# systemctl restart my_app_service
```

Repeat this step for all approved applications.

## 4. Rollback Procedure

To roll back a deployment, you can simply replace the files in the destination directory with the previous version of the application. This process is simplified if you use versioned deployment directories.

For example, instead of deploying directly to `/var/www/my_app_service`, you could deploy to `/var/www/my_app_service_v2` and then update a symbolic link:

```bash
# New deployment
cp -r ${SOURCE_DIR}/app1 /var/www/my_app_service_v2
ln -sfn /var/www/my_app_service_v2 /var/www/my_app_service

# To roll back to v1
ln -sfn /var/www/my_app_service_v1 /var/www/my_app_service
```
This allows for near-instant rollbacks.
