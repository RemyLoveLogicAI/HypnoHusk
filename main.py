import os
import yaml
import sqlite3
import tarfile
import shutil
import json
from datetime import datetime

# --- Configuration Loading ---
def load_config(config_path='config.yaml'):
    """Loads the configuration from a YAML file."""
    print(f"Loading configuration from {config_path}...")
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    print("Configuration loaded successfully.")
    return config

# --- Database Management ---
def setup_database(db_path):
    """Sets up the SQLite database and creates the applications table if it doesn't exist."""
    print(f"Setting up database at {db_path}...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applications (
            app_name TEXT PRIMARY KEY,
            last_analysis_timestamp TEXT,
            status TEXT,
            analysis_results TEXT,
            notes TEXT
        )
    ''')
    conn.commit()
    print("Database setup complete.")
    return conn

def update_app_record(conn, app_name, status, analysis_results, notes=""):
    """Inserts or updates a record for an application in the database."""
    timestamp = datetime.now().isoformat()
    analysis_json = json.dumps(analysis_results)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO applications (app_name, last_analysis_timestamp, status, analysis_results, notes)
        VALUES (?, ?, ?, ?, ?)
    ''', (app_name, timestamp, status, analysis_json, notes))
    conn.commit()

# --- Application Analysis ---
def analyze_application(app_path, analysis_config):
    """Analyzes a single application based on the rules in the config."""
    app_name = os.path.basename(app_path)
    print(f"Analyzing application: {app_name}...")
    results = {"discrepancies": []}

    # 1. Check for required files
    for required_file in analysis_config.get('required_files', []):
        file_path = os.path.join(app_path, required_file)
        if not os.path.exists(file_path):
            results["discrepancies"].append(f"Missing required file: {required_file}")

    # 2. Check version consistency
    version_config = analysis_config.get('version_check', {})
    if version_config:
        version_file_path = os.path.join(app_path, version_config['file'])
        expected_version = version_config['expected_version']
        if os.path.exists(version_file_path):
            with open(version_file_path, 'r') as f:
                actual_version = f.read().strip()
            if actual_version != expected_version:
                results["discrepancies"].append(f"Version mismatch: Expected {expected_version}, found {actual_version}")
        else:
            # This is already covered by required files check if version file is required
            pass

    if not results["discrepancies"]:
        print(f"  -> {app_name}: OK")
    else:
        for issue in results["discrepancies"]:
            print(f"  -> {app_name}: {issue}")

    return results

# --- Packaging ---
def package_applications(source_dir, dest_dir, archive_name, applications):
    """Packages the specified applications into a TAR.GZ archive."""
    if not applications:
        print("No applications to package.")
        return

    # Create a temporary staging directory
    staging_dir = "staging"
    if os.path.exists(staging_dir):
        shutil.rmtree(staging_dir)
    os.makedirs(staging_dir)
    print(f"Created temporary staging directory: {staging_dir}")

    # Copy application files to staging
    for app_name in applications:
        shutil.copytree(os.path.join(source_dir, app_name), os.path.join(staging_dir, app_name))
    print("Copied application files to staging.")

    # Create the destination directory if it doesn't exist
    if not os.path.exists(dest_dir):
        os.makedirs(dest_dir)

    # Create the archive
    archive_path = os.path.join(dest_dir, archive_name)
    print(f"Creating archive: {archive_path}...")
    with tarfile.open(archive_path, "w:gz") as tar:
        tar.add(staging_dir, arcname=os.path.basename(source_dir))

    # Clean up staging directory
    shutil.rmtree(staging_dir)
    print("Cleaned up staging directory.")
    print("Archiving complete.")

# --- Reporting ---
def generate_analysis_report(conn, report_path="analysis_report.md"):
    """Generates a markdown report from the analysis data in the database."""
    print(f"Generating analysis report: {report_path}...")
    cursor = conn.cursor()
    cursor.execute("SELECT app_name, last_analysis_timestamp, status, analysis_results FROM applications")
    records = cursor.fetchall()

    with open(report_path, 'w') as f:
        f.write("# Application Analysis Report\n\n")
        f.write(f"Report generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write("| Application | Status | Timestamp | Discrepancies |\n")
        f.write("|-------------|--------|-----------|---------------|\n")
        for row in records:
            app_name, timestamp, status, analysis_json = row
            analysis_results = json.loads(analysis_json)
            discrepancies = "<br>".join(analysis_results['discrepancies']) if analysis_results['discrepancies'] else "None"
            f.write(f"| {app_name} | {status} | {timestamp} | {discrepancies} |\n")
    print("Report generation complete.")


# --- Main Execution ---
def main():
    """Main function to orchestrate the process."""
    config = load_config()

    # Setup database
    db_conn = setup_database(config['database']['file'])

    # Discover and analyze applications
    source_dir = config['app_source_dir']
    app_names = [d for d in os.listdir(source_dir) if os.path.isdir(os.path.join(source_dir, d))]

    for app_name in app_names:
        app_path = os.path.join(source_dir, app_name)
        analysis_results = analyze_application(app_path, config['analysis'])
        update_app_record(db_conn, app_name, 'ANALYZED', analysis_results)

    # Package applications
    package_applications(
        source_dir,
        config['archive_destination_dir'],
        config['archive_filename'],
        app_names
    )

    # Generate report
    generate_analysis_report(db_conn)

    # Close the database connection
    db_conn.close()
    print("\nProcess finished successfully.")

if __name__ == "__main__":
    main()
