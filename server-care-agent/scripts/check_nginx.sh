#!/bin/bash

if ! command -v nginx &> /dev/null
then
    echo "Nginx not installed."
    exit 1
fi

nginx -t
