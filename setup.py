"""Setup configuration for ObsidianOS."""

from setuptools import setup, find_packages

setup(
    name="obsidian-os",
    version="0.1.0",
    description="Evolutionary AI Operating System",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.8",
    install_requires=[
        "cryptography>=3.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=6.0.0",
            "pytest-asyncio>=0.18.0",
        ]
    }
)