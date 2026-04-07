###############################################
# BASE IMAGE
###############################################
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

###############################################
# SYSTEM DEPENDENCIES
###############################################
RUN apt-get update && apt-get install -y software-properties-common \
    && add-apt-repository ppa:deadsnakes/ppa -y \
    && apt-get update && apt-get install -y \
    git \
    python3.11 \
    python3.11-dev \
    python3.11-distutils \
    python3-pip \
    python3-setuptools \
    python-is-python3 \
    unzip \
    && update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.11 1 \
    && rm -rf /var/lib/apt/lists/*

###############################################
# PYTHON DEPENDENCIES
###############################################
RUN python3.11 -m pip install --upgrade pip \
    && python3.11 -m pip install "pytest>=8.0,<9.0" "click>=8.0,<8.2" "PyYAML>=6.0,<7.0" cryptography

###############################################
# WORKING DIRECTORY + GIT SETUP
###############################################
WORKDIR /app

RUN printf '[build-system]\nrequires = ["setuptools>=61.0"]\nbuild-backend = "setuptools.build_meta"\n\n[project]\nname = "mdlint"\nversion = "0.1.0"\ndependencies = [\n    "click>=8.0,<8.2",\n    "PyYAML>=6.0,<7.0"\n]\n\n[project.scripts]\nmdlint = "mdlint.cli:main"\n' > pyproject.toml \
    && mkdir -p mdlint \
    && touch mdlint/__init__.py mdlint/cli.py \
    && git init \
    && git config --global user.email "agent@example.com" \
    && git config --global user.name "Agent" \
    && echo "# Workspace" > README.md \
    && git add README.md pyproject.toml mdlint/ \
    && git commit -m "Initial commit" \
    && python3.11 -m pip install -e . \
    && rm -rf mdlint

###############################################
# EVALUATION ASSETS DIRECTORY
###############################################
# Populated at RUNTIME by the evaluation script.
RUN mkdir -p /eval_assets

CMD ["/bin/bash"]F