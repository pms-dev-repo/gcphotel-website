# GCP commercial website

The existing Cloud Run service serves Enterprise at / and /enterprise/, plus /premium/ and /connected/. Each route renders the shared Jinja template with its original theme. Product WebPs come from the isolated GCP Hotel interfaces.

Install requirements.txt and run python -m unittest. Tests mock SMTP. Run python server.py locally for static review. Only the two public HTTPS origins can submit production inquiries.

The runtime reads WEBSITE_SMTP_PASSWORD from Secret Manager. Never put credentials into the build or local files. The existing main branch trigger builds the container. Pin traffic to the current revision before a release, verify the tagged candidate, then promote it explicitly.

Contact throttling and ten-minute duplicate suppression are local to a process. State resets on cold starts and is independent across instances. SMTP acceptance does not guarantee inbox placement.
