#!/usr/bin/env python3
"""
Nextcloud WebDAV Client for Claude Desktop
Enables file access to Nextcloud via WebDAV
"""

import sys
import argparse
from pathlib import Path

try:
    from webdav4.client import Client
except ImportError:
    print("Error: webdav4 not installed. Install with: pip3 install webdav4", file=sys.stderr)
    sys.exit(1)

# Nextcloud Credentials - CONFIGURE THESE
WEBDAV_URL = "https://your-nextcloud-instance.com/remote.php/dav/files/username/"
USERNAME = "your-username"
PASSWORD = "your-password"


def get_client():
    """Create WebDAV client with authentication"""
    return Client(WEBDAV_URL, auth=(USERNAME, PASSWORD))


def list_files(remote_path="/"):
    """List files and directories"""
    client = get_client()
    try:
        items = client.ls(remote_path, detail=True)
        for item in items:
            item_type = "DIR " if item['type'] == 'directory' else "FILE"
            size = item.get('size', 0)
            print(f"{item_type}\t{size:>10}\t{item['name']}")
    except Exception as e:
        print(f"Error listing {remote_path}: {e}", file=sys.stderr)
        sys.exit(1)


def download_file(remote_path, local_path=None):
    """Download file from Nextcloud"""
    client = get_client()
    if local_path is None:
        local_path = Path(remote_path).name
    
    try:
        client.download_file(remote_path, local_path)
        print(f"Downloaded: {remote_path} -> {local_path}")
    except Exception as e:
        print(f"Error downloading {remote_path}: {e}", file=sys.stderr)
        sys.exit(1)


def upload_file(local_path, remote_path=None):
    """Upload file to Nextcloud"""
    client = get_client()
    
    # If no remote_path given, upload to root with same name
    if remote_path is None:
        remote_path = Path(local_path).name
    # If remote_path ends with / or is a directory, append filename
    elif remote_path.endswith('/'):
        remote_path = remote_path + Path(local_path).name
    else:
        # Check if remote_path is a directory
        try:
            info = client.info(remote_path)
            if info.get('type') == 'directory':
                remote_path = remote_path.rstrip('/') + '/' + Path(local_path).name
        except:
            pass  # If doesn't exist or error, treat as filename
    
    try:
        client.upload_file(local_path, remote_path)
        print(f"Uploaded: {local_path} -> {remote_path}")
    except Exception as e:
        print(f"Error uploading {local_path}: {e}", file=sys.stderr)
        sys.exit(1)


def mkdir(remote_path):
    """Create directory"""
    client = get_client()
    try:
        client.mkdir(remote_path)
        print(f"Created directory: {remote_path}")
    except Exception as e:
        print(f"Error creating directory {remote_path}: {e}", file=sys.stderr)
        sys.exit(1)


def delete(remote_path):
    """Delete file or directory"""
    client = get_client()
    try:
        client.remove(remote_path)
        print(f"Deleted: {remote_path}")
    except Exception as e:
        print(f"Error deleting {remote_path}: {e}", file=sys.stderr)
        sys.exit(1)


def get_file_content(remote_path):
    """Display file content directly (for small text files)"""
    client = get_client()
    try:
        content = client.download_file(remote_path, None)
        print(content.decode('utf-8'))
    except Exception as e:
        print(f"Error reading {remote_path}: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Nextcloud WebDAV Client")
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # list
    list_parser = subparsers.add_parser('list', aliases=['ls'], help='List files')
    list_parser.add_argument('path', nargs='?', default='/', help='Remote path')
    
    # download
    dl_parser = subparsers.add_parser('download', aliases=['get'], help='Download file')
    dl_parser.add_argument('remote_path', help='Remote file path')
    dl_parser.add_argument('local_path', nargs='?', help='Local destination')
    
    # upload
    ul_parser = subparsers.add_parser('upload', aliases=['put'], help='Upload file')
    ul_parser.add_argument('local_path', help='Local file path')
    ul_parser.add_argument('remote_path', nargs='?', help='Remote destination')
    
    # mkdir
    mkdir_parser = subparsers.add_parser('mkdir', help='Create directory')
    mkdir_parser.add_argument('path', help='Remote directory path')
    
    # delete
    del_parser = subparsers.add_parser('delete', aliases=['rm'], help='Delete file/directory')
    del_parser.add_argument('path', help='Remote path')
    
    # cat
    cat_parser = subparsers.add_parser('cat', help='Show file content')
    cat_parser.add_argument('path', help='Remote file path')
    
    args = parser.parse_args()
    
    if args.command in ['list', 'ls']:
        list_files(args.path)
    elif args.command in ['download', 'get']:
        download_file(args.remote_path, args.local_path)
    elif args.command in ['upload', 'put']:
        upload_file(args.local_path, args.remote_path)
    elif args.command == 'mkdir':
        mkdir(args.path)
    elif args.command in ['delete', 'rm']:
        delete(args.path)
    elif args.command == 'cat':
        get_file_content(args.path)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
