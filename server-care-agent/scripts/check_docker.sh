#!/bin/bash

if ! command -v docker &> /dev/null
then
    echo "Docker not installed."
    exit 1
fi

docker ps
