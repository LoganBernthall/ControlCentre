#!/bin/bash

##### Script for system discovery of Linux VM's #####

#Kernel and version
Kernel=$(uname -sr)
echo "Kernel and Version: $Kernel"

#OS
OS=$(. /etc/os-release && echo "$PRETTY_NAME")
echo "OS: $OS"

#CPU
CPU=$(lscpu | awk -F': +' '/Model name:/ {print $2}')
echo "CPU: $CPU"

#Updates 
Updates=$(apt list --upgradable 2>/dev/null | grep -c '/')
echo "Updates found: $Updates"