from setuptools import setup, find_packages

setup(
    name="legal-dialogue-rl",
    version="0.1.0",
    description="RL environment for legal dialogue/template selection",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.8",
    install_requires=[
        "gymnasium>=0.29.0",
        "numpy>=1.24.0",
        "stable-baselines3>=2.1.0",
        "torch>=2.0.0",
        "pyyaml>=6.0",
        "boto3>=1.28.0",
        "moto>=4.2.0",
        "pydantic>=2.0.0",
        "tensorboard>=2.14.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
        ],
    },
)
