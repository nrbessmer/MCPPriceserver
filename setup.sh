#!/bin/bash

# Target directory
TARGET="/Volumes/Rocket_XTRM/Projects/MCP Development"

# Check if the volume is mounted first
if [ ! -d "/Volumes/Rocket_XTRM" ]; then
    echo "Error: Rocket_XTRM is not mounted."
    exit 1
fi

echo "Creating directory structure in: $TARGET"

# Create the main structure
# This creates src, include, libs, and sub-directories in one go
mkdir -p "$TARGET"/{src,include,libs,build,docs,tests,resources/icons}

# Optional: Create placeholder files to keep the structure if using Git
touch "$TARGET"/src/main.cpp
touch "$TARGET"/CMakeLists.txt
touch "$TARGET"/.gitignore

echo "Done! Structure created:"
ls -F "$TARGET"
