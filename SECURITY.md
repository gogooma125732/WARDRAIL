# Security Policy

## Supported versions

Security fixes are provided for the latest `0.1.x` release. Earlier versions and unreleased commits are not supported.

## Reporting a vulnerability

Please use GitHub's **Report a vulnerability** option on the repository's Security tab, when available. Include the affected version, a minimal reproduction, the expected and actual behavior, and the possible impact. Do not include live credentials or sensitive user data.

If private vulnerability reporting is unavailable, contact the maintainer through their GitHub profile to arrange a private channel before sharing technical details. Please do not publish exploit details in a public issue.

The maintainer will acknowledge reports as soon as practical, investigate the impact, and coordinate a fix and disclosure with the reporter. No response-time guarantee is offered.

## Deployment scope

WARDRAIL is a defense layer for LLM inputs. It does not provide authentication, authorization, network isolation, output filtering, or complete protection against prompt injection. Keep the classifier endpoint private, apply access controls to the gateway, protect API keys, and test policies against the models and workloads you deploy.
