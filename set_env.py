import subprocess
import os

env_vars = {
    "SCRAPINGDOG_API_KEY": "69985220f3a26d020a62f9a6",
    "GMAIL_ADDRESS": "mayurvaidya902189@gmail.com",
    "GMAIL_APP_PASSWORD": "ywtm csnp qnpr jhwl",
    "RECIPIENT_EMAIL": "mayurvaidya902189@gmail.com",
    "CRON_SECRET": "linkedin-jobs-agent-secret-2024"
}

def set_env(name, value):
    print(f"Setting {name}...")
    # Remove if exists
    subprocess.run(["vercel", "env", "rm", name, "production", "-y"], capture_output=True)
    # Add new
    # We pipe the value and then 'n' for the "sensitive" prompt
    input_str = f"{value}\nn\n"
    process = subprocess.Popen(
        ["vercel", "env", "add", name, "production"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    stdout, stderr = process.communicate(input=input_str)
    print(stdout)
    if stderr:
        print(f"Error for {name}: {stderr}")

if __name__ == "__main__":
    for name, value in env_vars.items():
        set_env(name, value)
    print("All env vars set. Now deploying...")
    subprocess.run(["vercel", "--prod", "--yes"])
