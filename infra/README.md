# Deploying to Azure

Everything here runs in **Azure Cloud Shell** (portal.azure.com, then the `>_` icon, then **Bash**). The Azure CLI is already installed and signed in there.

## 0. Make the container image readable by Azure (once)

After the first GitHub Actions run on `main` pushes the image:

1. On GitHub, go to your profile → **Packages** → `faceid-attendance-azure` → **Package settings**.
2. Under **Danger Zone**, choose **Change visibility** and set it to **Public**.

The image only contains code and public LFW-derived vectors.

## 1. First deploy (about 5 min)

```bash
curl -fsSLO https://raw.githubusercontent.com/sapphire-rapid/faceid-attendance-azure/main/infra/deploy.sh
bash deploy.sh
```

If the repo is still private, the `curl` won't work. Paste the contents of `deploy.sh` into Cloud Shell instead.

If you see `RequestDisallowedByAzure` or a region error, your student subscription doesn't allow that region. Check which regions it allows:

```bash
az policy assignment list --query "[].parameters.listOfAllowedLocations.value" -o tsv
```

Then rerun with one of them, for example `LOC=koreacentral bash deploy.sh`. Not every allowed region offers Container Apps: India South Central doesn't, and the error message lists the ones that do.

If the app ends up in a `Failed` state because the image was still private, make it public, then run `az containerapp delete -n faceid-api -g rg-faceid --yes` and rerun the create command. Updating an app that's stuck in `Failed` doesn't recover it.

## 2. Test it

```bash
APP_URL=https://$(az containerapp show -n faceid-api -g rg-faceid --query properties.configuration.ingress.fqdn -o tsv)
curl $APP_URL/health                     # first call after idle: ~30-60 s cold start
curl -O https://raw.githubusercontent.com/sapphire-rapid/faceid-attendance-azure/main/api/artifacts/collage.jpg
curl -F "photo=@collage.jpg" $APP_URL/attendance
```

Interactive docs, where you can upload a photo from the browser, are at `$APP_URL/docs`.

## 3. Auto-deploy from GitHub (optional, OIDC: no passwords stored)

```bash
RG=rg-faceid
SUB=$(az account show --query id -o tsv); TENANT=$(az account show --query tenantId -o tsv)
APPID=$(az ad app create --display-name faceid-github --query appId -o tsv)
az ad sp create --id $APPID -o none
az role assignment create --assignee $APPID --role Contributor --scope /subscriptions/$SUB/resourceGroups/$RG -o none
az ad app federated-credential create --id $APPID --parameters '{"name":"github-main","issuer":"https://token.actions.githubusercontent.com","subject":"repo:sapphire-rapid/faceid-attendance-azure:ref:refs/heads/main","audiences":["api://AzureADTokenExchange"]}'
echo "AZURE_CLIENT_ID=$APPID  AZURE_TENANT_ID=$TENANT  AZURE_SUBSCRIPTION_ID=$SUB"
```

Then go to GitHub → repo **Settings** → **Secrets and variables** → **Actions**:

- Add three **secrets**: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID`, using the values printed above.
- Add two **variables**: `AZURE_CONTAINERAPP_NAME` = `faceid-api` and `AZURE_RESOURCE_GROUP` = `rg-faceid`.

From then on, every push to `main` that touches `api/` builds, tests and rolls out a new revision.

If `az ad app create` fails with a permissions error, your university directory blocks app registrations. Skip this step and update by hand after each push:

```bash
az containerapp update -n faceid-api -g rg-faceid --image ghcr.io/sapphire-rapid/faceid-attendance-azure:latest
```

## 4. Cost guard (2 min, portal)

Go to **Cost Management → Budgets → Add**, set a ₹500 monthly budget, and turn on email alerts at 50% and 90%.

With min replicas set to 0, the app costs almost nothing while idle.

## Clean up

```bash
az group delete -n rg-faceid --yes   # deletes everything this project created
```
