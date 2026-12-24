#!/bin/bash
set -e

APP_USER="eliyahon" # same as GOOGLE_ACCOUNT_NAME in run_frontend_in_gcp.sh (without the @post.bgu.ac.il or @gmail.com part)
APP_HOME="/home/${APP_USER}"
VENV_DIR="${APP_HOME}/venv"

apt-get update
apt-get install -y python3-venv python3-pip

# Create the user if it doesn't exist yet (it is normally created on the first SSH login)
id -u "${APP_USER}" >/dev/null 2>&1 || useradd -m -s /bin/bash "${APP_USER}"

# Create venv as the normal user (not root)
sudo -u "${APP_USER}" bash -lc "
python3 -m venv '${VENV_DIR}'
source '${VENV_DIR}/bin/activate'
pip install --upgrade pip
pip install \
  'Flask==2.0.2' \
  'Werkzeug==2.3.8' \
  'flask-restful==0.3.9' \
  'nltk==3.6.3' \
  'pandas' \
  'pyarrow' \
  'google-cloud-storage' \
  'numpy>=1.23.2,<3'
"

# Run the search engine as a service: it starts when the machine starts, and again after a crash.
# The first time it is started manually, after the code and the index are copied (step 7 in
# run_frontend_in_gcp.sh)
cat > /etc/systemd/system/search-engine.service << EOF
[Unit]
Description=Wikipedia search engine
After=network-online.target
Wants=network-online.target

[Service]
User=${APP_USER}
WorkingDirectory=${APP_HOME}
ExecStart=${VENV_DIR}/bin/python ${APP_HOME}/search_frontend.py
Restart=always
RestartSec=10
StandardOutput=append:${APP_HOME}/frontend.log
StandardError=append:${APP_HOME}/frontend.log

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable search-engine
echo "Startup script finished"
