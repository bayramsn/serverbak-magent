with open("/app/server-care-agent/install.sh", "r") as f:
    lines = f.readlines()

with open("/app/server-care-agent/install.sh", "w") as f:
    for line in lines:
        if 'cp $DIR/config.yaml "$DIR/config.yaml.bak.$(date +F_%T)"' in line:
            f.write('    cp $DIR/config.yaml "$DIR/config.yaml.bak.$(date +%F_%T)"\n')
        else:
            f.write(line)
