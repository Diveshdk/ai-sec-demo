# Deploy to Google Cloud Run (app + NeMo Retriever in one container)

The `Dockerfile` builds one image with two Python environments: the demo app and the NVIDIA NeMo Retriever
service. `scripts/cloudrun_start.sh` starts the app on `$PORT`, starts the Retriever beside it, and loads the
demo documents. Cloud Run keeps no files between cold starts here, so the documents are loaded again each
time it starts, and files uploaded on the demo page are lost when it stops.

Measured idle memory for both services together: about 0.9 GB before any documents. Use 2 GiB.

## Steps in the Google Cloud console (works in a phone browser in "Desktop site" mode)

1. console.cloud.google.com: sign in and set up billing.
2. Billing > Budgets & alerts: create a small budget (for example $1) with email alerts.
3. Create a project.
4. Cloud Run > Create service > "Continuously deploy from a repository" > Set up with Cloud Build.
   Connect GitHub, pick this repository and the branch `render-deploy`, build type **Dockerfile**
   (path `/Dockerfile`). Enable the APIs it asks for.
5. Settings:
   - Region: asia-south1 (Mumbai)
   - Authentication: allow unauthenticated access (the app's own password protects it)
   - Container port: 8080
   - Memory 2 GiB, CPU 1
   - Minimum instances 0, maximum instances 1
   - Startup CPU boost: on
   - Variables: `NVIDIA_API_KEY` and `DEMO_PASSWORD` (better: as secrets from Secret Manager).
     Never commit them or paste them anywhere else.
6. Create. The first build takes several minutes. Open the `.run.app` link and add `/demo`.

After the page loads, the Retriever needs about half a minute more to start and load the documents. The
demo page shows its status.
