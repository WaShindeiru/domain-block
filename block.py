#!/usr/bin/env python3

"""
Script to add/remove content to/from /etc/hosts
Usage: python update_hosts.py [add|remove] <content_file>
Example: python update_hosts.py add my_hosts.txt
"""

import sys
import os
import shutil
from datetime import datetime
from pathlib import Path
import tempfile


class HostsUpdater:
  def __init__(self):
    self.hosts_file = Path("/etc/hosts")
    self.backup_file = Path("/etc/hosts.backup")
    self.marker_start = "# === ADDED CONTENT START ==="
    self.marker_end = "# === ADDED CONTENT END ==="
    self.ipv6_marker = "# The following lines are desirable for IPv6 capable hosts"

  def check_root(self):
    """Check if script is running as root"""
    if os.geteuid() != 0:
      print("This script must be run as root")
      sys.exit(1)

  def validate_args(self, args):
    """Validate command line arguments"""
    if len(args) != 2 or args[1] not in ['add', 'remove']:
      print("Usage: python update_hosts.py [add|remove] <content_file>")
      print("  add    - Add content from file to /etc/hosts")
      print("  remove - Remove previously added content from /etc/hosts")
      sys.exit(1)

    # content_file = Path(args[2])
    content_file = Path("/home/washindeiru/significant/domain_block/domains.txt")
    if not content_file.exists():
      print(f"Error: Content file '{content_file}' not found")
      sys.exit(1)

    return args[1], content_file

  def backup_hosts(self):
    """Create backup of hosts file"""
    try:
      shutil.copy2(self.hosts_file, self.backup_file)
      print(f"Backup created at {self.backup_file}")
    except Exception as e:
      print(f"Error creating backup: {e}")
      sys.exit(1)

  def read_content(self, content_file):
    """Read content from the specified file"""
    try:
      with open(content_file, 'r') as f:
        return f.read().strip()
    except Exception as e:
      print(f"Error reading content file: {e}")
      sys.exit(1)

  def add_content(self, content_file):
    """Add content from file to /etc/hosts"""
    # Check if markers already exist
    with open(self.hosts_file, 'r') as f:
      hosts_content = f.read()

    if self.marker_start in hosts_content:
      print("Error: Content markers already exist in /etc/hosts")
      print("Please remove existing content first or edit manually")
      sys.exit(1)

    # Create backup
    self.backup_hosts()

    # Read new content
    new_content = self.read_content(content_file)

    # Read current hosts file
    with open(self.hosts_file, 'r') as f:
      lines = f.readlines()

    # Create temp file
    with tempfile.NamedTemporaryFile(mode='w', delete=False) as temp:
      temp_path = temp.name
      inserted = False

      for line in lines:
        # If we find the IPv6 marker, insert our content before it
        if line.strip() == self.ipv6_marker and not inserted:
          temp.write(f"{self.marker_start}\n")
          temp.write(f"# Content added from {content_file} on {datetime.now()}\n")
          temp.write(new_content)
          temp.write(f"\n{self.marker_end}\n\n")
          inserted = True
        temp.write(line)

      # If IPv6 marker wasn't found, append to end
      if not inserted:
        temp.write(f"\n{self.marker_start}\n")
        temp.write(f"# Content added from {content_file} on {datetime.now()}\n")
        temp.write(new_content)
        temp.write(f"\n{self.marker_end}\n")

    # Replace hosts file with temp file
    try:
      shutil.move(temp_path, self.hosts_file)
      print(f"Content added successfully from {content_file}")
      print("Changes will take effect immediately")
    except Exception as e:
      print(f"Error updating hosts file: {e}")
      if os.path.exists(temp_path):
        os.unlink(temp_path)
      sys.exit(1)

  def remove_content(self):
    """Remove previously added content from /etc/hosts"""
    # Check if markers exist
    with open(self.hosts_file, 'r') as f:
      hosts_content = f.read()

    if self.marker_start not in hosts_content:
      print("No added content found (markers not present)")
      sys.exit(0)

    # Create backup
    self.backup_hosts()

    # Read current hosts file
    with open(self.hosts_file, 'r') as f:
      lines = f.readlines()

    # Create temp file
    with tempfile.NamedTemporaryFile(mode='w', delete=False) as temp:
      temp_path = temp.name
      in_block = False

      for line in lines:
        stripped = line.strip()

        if stripped == self.marker_start:
          in_block = True
          continue

        if stripped == self.marker_end:
          in_block = False
          continue

        if not in_block:
          temp.write(line)

    # Replace hosts file with temp file
    try:
      shutil.move(temp_path, self.hosts_file)
      print("Previously added content removed successfully")
    except Exception as e:
      print(f"Error updating hosts file: {e}")
      if os.path.exists(temp_path):
        os.unlink(temp_path)
      sys.exit(1)

  def run(self, args):
    """Main execution method"""
    self.check_root()
    action, content_file = self.validate_args(args)

    if action == 'add':
      self.add_content(content_file)
    elif action == 'remove':
      self.remove_content()


def main():
  updater = HostsUpdater()
  updater.run(sys.argv)
  os.chmod('/etc/hosts', 0o644)


if __name__ == "__main__":
  main()