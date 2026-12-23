"""Resolve the CLI's selected temporary credentials without displaying them."""

import json
import os
import subprocess

import boto3


def lab_session(region, profile=None):
    command = [os.environ.get("AWS_CLI", "aws"), "configure", "export-credentials", "--format", "process"]
    if profile:
        command.extend(["--profile", profile])
    credentials = json.loads(subprocess.check_output(command, text=True))
    return boto3.Session(
        aws_access_key_id=credentials["AccessKeyId"],
        aws_secret_access_key=credentials["SecretAccessKey"],
        aws_session_token=credentials.get("SessionToken"),
        region_name=region,
    )


def stack_outputs(session, stack_name):
    stack = session.client("cloudformation").describe_stacks(StackName=stack_name)["Stacks"][0]
    if stack["StackStatus"] not in ("CREATE_COMPLETE", "UPDATE_COMPLETE"):
        raise RuntimeError(f"Stack is not ready: {stack['StackStatus']}")
    return {output["OutputKey"]: output["OutputValue"] for output in stack["Outputs"]}
