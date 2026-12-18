# Security Policy

## Supported Versions

Security fixes go into the latest release only.

## Reporting a Vulnerability

Please do not open a public issue. Report it privately through GitHub: the **Security** tab of this repository, then **Report a vulnerability** (https://github.com/fabriziosalmi/UglyFeed/security/advisories/new).

The fix is prepared privately and released together with the advisory. Reporters are credited in the advisory unless they prefer otherwise.

## Deployment

The GUI (port 8501) changes the configuration, runs the scripts and holds the API keys. It asks for a password (`UGLYFEED_GUI_PASSWORD`, or a random one printed in the log) and should not be published beyond `127.0.0.1` without HTTPS in front of it. Port 8001 serves only the generated feed.
