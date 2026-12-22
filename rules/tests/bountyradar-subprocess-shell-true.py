import subprocess

cmd = ["subfinder", "-d", "example.com"]
# ok: bountyradar-subprocess-shell-true
subprocess.run(cmd)
# ruleid: bountyradar-subprocess-shell-true
subprocess.run("subfinder -d example.com", shell=True)
