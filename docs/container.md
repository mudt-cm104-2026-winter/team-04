# Container

## Why does the app run in a container at all?

A container runs separately from the machine it is on. The image contains everything the app needs to run: Python, the libraries and our code. Because of this, the app runs the same way on every machine, and it no longer depends on what is installed on someone's laptop. This solves the problem of "it works on my machine, but not on yours".

## Which base image, and why that one?

We use `python:3.12-slim`. It is an official Docker image, so it is maintained and checked. The version is pinned and we do not use `:latest`, so every team member gets the same Python version (3.12). The `-slim` variant contains only the minimum, so the image is smaller and does not take up as much space.

## What does each step in our Dockerfile achieve?

- **`FROM`** is our base image. It gives us Debian with Python already installed, so we don't have to install Python ourselves.
- **`WORKDIR`** creates a working directory inside the image, so our files are not put directly into the root folder. All the following steps work from there.
- **`COPY requirements.txt`** copies the list of required libraries into the image. We copy it before the code on purpose (see below).
- **`RUN pip install`** installs those libraries once, when the image is built. After that, every container from this image already has them.
- **`COPY app/`** copies our code into the image. It comes after the install, so when only our code changes, Docker reuses the installed libraries and rebuilds in seconds instead of installing everything again.
- **`EXPOSE`** documents that the app uses port 8000. It does not open the port.
- **`RUN useradd`** creates a normal user without special rights. It comes after the install, because the install still needs root.
- **`USER`** makes the app run as that user instead of root. If someone ever takes over the app, they get fewer rights (least privilege).
- **`CMD`** is the command that runs every time a container starts. It starts the app with uvicorn. It makes the app listen on 0.0.0.0, so it accepts connections from outside the container. Without that, the browser could not reach it.
