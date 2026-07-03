#!/bin/bash

if ! command -v mysqladmin &> /dev/null
then
    echo "MySQL not installed."
    exit 1
fi

mysqladmin ping
