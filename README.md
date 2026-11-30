# GCP Hotel website

Commercial site for www.gcphotel.net, maintained separately from the GCP application.

The site lives in `site/` and has no install or build step. Serve that directory over HTTP for local testing. The Dockerfile serves the same files on port 8080 with NGINX for the `gcphotel-website` Cloud Run service in `us-east4`.

The product preview uses fictional data and runs in the browser. Demo request links explain current availability and lead to the preview. The site has no demo intake endpoint and collects no demo information.
