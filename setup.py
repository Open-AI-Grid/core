#!/usr/bin/env python3
"""
Setup script for Open AI Grid Node
"""

from setuptools import setup, find_packages

with open("requirements.txt") as f:
    requirements = f.read().splitlines()

with open("VERSION", encoding="utf-8") as f:
    project_version = f.read().strip()

setup(
    name="open-ai-grid-node",
    version=project_version,
    description="A fully peer-to-peer distributed AI computing platform",
    author="Open AI Grid Contributors",
    packages=find_packages(),
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "aig-node=cli.main:cli",
        ],
    },
    python_requires=">=3.10",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
