# Infrastructure as Code: Principles and Application

## What Infrastructure as Code is

Infrastructure as Code (IaC) is the practice of defining and managing computing environments through machine-readable files instead of manual configuration. Traditionally, an administrator prepared a server by following written instructions: installing software, creating folders, editing configuration files and starting services by hand. Each manual step is a chance for error, and two machines prepared from the same instructions often end up slightly different. IaC replaces these instructions with code that a computer executes the same way every time. The environment becomes a product of the code, so it can be created, inspected, versioned and recreated on demand.

## Declarative and imperative approaches

IaC tools follow one of two styles. In the declarative style, used by Terraform and AWS CloudFormation, the engineer describes the desired end state, such as "three servers with this configuration", and the tool works out which actions are needed to reach it. In the imperative style, the engineer writes the steps to perform in order. Our project uses the imperative style: `scripts/setup.py` is a Python program that validates the environment, creates directories, builds a virtual environment, installs dependencies and starts the application. Tools such as Ansible combine both styles, expressing desired states through tasks that check before they act. A well-written imperative script can achieve many declarative benefits by checking the current state before each step, which is the approach our script takes.

## Core principles

**Automation** removes manual work from the setup process. In our project, a single command, `py scripts\setup.py`, replaces about six manual steps. This saves time and also eliminates mistakes such as installing packages into the wrong Python environment or forgetting to create a configuration file.

**Repeatability** means the same code produces the same environment on every machine and every time it runs. Our script installs dependencies from `requirements.txt` into a project-local virtual environment, `.venv`, so the application does not depend on whatever happens to be installed globally on a developer's computer. Any team member, or the lecturer, can clone the repository and reach the same working state. This reduces the familiar "it works on my machine" problem.

**Idempotency** means that running the same operation several times has the same effect as running it once. This is essential because automation is often run repeatedly, for example after a partial failure or when re-deploying. Our script checks before acting at every step: it creates directories and configuration files only if they are missing and never overwrites a user's edited settings; it reuses an existing virtual environment; it reinstalls dependencies only when a hash of `requirements.txt` has changed; and it checks the application's health endpoint so that a second copy of the server is never started. Our automated tests verify this by running the script twice and confirming that the second run creates nothing new.

**Version control** treats infrastructure definitions like application code. Because the setup script, configuration template and ignore rules are stored in Git alongside the application, every change to the environment is recorded, attributed to a team member and reversible. Generated or private files, such as the virtual environment, logs and local configuration, are excluded from Git. This keeps the repository clean and prevents secrets from being committed.

**Reduced manual configuration** follows from the principles above. Our script creates a working configuration file from a committed template with safe defaults, and it detects common problems itself, including an unsupported Python version, missing project files or a port already in use. Each problem produces a clear message and a distinct exit code, so failures are visible and can be diagnosed, rather than leaving the environment half-configured.

## Benefits and challenges

IaC improves consistency, speeds up the setup of new environments and makes infrastructure reviewable and testable like any other code. Our team applied this by writing automated tests for both the application and the setup script. IaC also brings challenges. Scripts must handle many possible starting states, which adds complexity; poorly designed automation can repeat mistakes at scale; and teams must learn new tools and practices. Platform differences are another limitation: our script was developed and tested on Windows, and its Linux and macOS support has not yet been verified.

## Conclusion

Infrastructure as Code turns environment setup from an error-prone manual task into a reliable, repeatable and reviewable process. Even at the small scale of our Flask restaurant menu application, a standard-library Python script demonstrates the central ideas of automation, repeatability, idempotency, version control and reduced manual configuration, which are the same principles that underpin industry tools such as Terraform and Ansible.
