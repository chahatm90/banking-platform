# Digital Banking Platform — AKS Cloud-Native Application

## Architecture Overview

A production-grade, cloud-native digital banking application built on Azure Kubernetes Service (AKS)
with three Java microservices, full IaC (Terraform), Kubernetes manifests, and Azure DevOps CI/CD pipelines.

### Microservices
| Service              | Port | Description                             |
|----------------------|------|-----------------------------------------|
| frontend-service     | 8080 | Spring Boot MVC + Thymeleaf UI          |
| banking-core-service | 8081 | Customer & Account management REST API  |
| transaction-service  | 8082 | Deposit, withdraw, transfer REST API    |

---

## Project Structure

```
banking-app/
├── docs/                         # Architecture documentation
├── terraform/                    # Infrastructure as Code
│   ├── modules/
│   │   ├── vnet/                 # Virtual Network
│   │   ├── aks/                  # AKS Cluster
│   │   ├── acr/                  # Container Registry
│   │   ├── postgres/             # PostgreSQL Flexible Server
│   │   ├── keyvault/             # Key Vault
│   │   ├── log-analytics/        # Log Analytics Workspace
│   │   └── app-gateway/          # Application Gateway (WAF)
│   ├── providers.tf
│   ├── main.tf
│   ├── variables.tf
│   └── outputs.tf
├── frontend-service/             # Spring Boot MVC frontend
├── banking-core-service/         # Banking core REST API
├── transaction-service/          # Transaction REST API
├── k8s/                          # Kubernetes manifests
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── secrets.yaml
│   ├── serviceaccount.yaml
│   ├── keyvault-secretprovider.yaml
│   ├── frontend-deployment.yaml
│   ├── banking-core-deployment.yaml
│   ├── transaction-deployment.yaml
│   ├── services.yaml
│   ├── ingress.yaml
│   └── hpa.yaml
└── pipelines/
    ├── ci-pipeline.yml
    └── cd-pipeline.yml
```

---

## Step 1 — Bootstrap Terraform Backend

```bash
# Create storage for Terraform state
az group create --name rg-banking-tfstate --location eastus
az storage account create --name stbankingtfstate --resource-group rg-banking-tfstate \
  --sku Standard_LRS --kind StorageV2
az storage container create --name tfstate --account-name stbankingtfstate
```

## Step 2 — Deploy Infrastructure

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your subscription ID and settings

terraform init
terraform validate
terraform plan -out=tfplan
terraform apply tfplan
```

## Step 3 — Configure kubectl

```bash
az aks get-credentials \
  --resource-group rg-banking-prod \
  --name aks-banking-prod \
  --overwrite-existing
```

## Step 4 — Update K8s Manifests

Before applying, replace placeholder values:
```bash
# Set your actual values
ACR_NAME="acrbanking<suffix>.azurecr.io"
POSTGRES_HOST="psql-banking-prod.postgres.database.azure.com"
DB_USERNAME="bankingadmin"
DB_PASSWORD="<from-key-vault>"
KEY_VAULT_NAME="kv-banking-prod-<suffix>"
TENANT_ID="<your-tenant-id>"

# Update secrets.yaml with real values (use Key Vault CSI in production)
# Update keyvault-secretprovider.yaml with KEY_VAULT_NAME and TENANT_ID
# Update ingress.yaml with your subscription/resource group details
```

## Step 5 — Apply Kubernetes Manifests

```bash
cd k8s
kubectl apply -f namespace.yaml
kubectl apply -f serviceaccount.yaml
kubectl apply -f configmap.yaml
kubectl apply -f keyvault-secretprovider.yaml
kubectl apply -f secrets.yaml          # Or use Key Vault CSI
kubectl apply -f banking-core-deployment.yaml
kubectl apply -f transaction-deployment.yaml
kubectl apply -f frontend-deployment.yaml
kubectl apply -f services.yaml
kubectl apply -f ingress.yaml
kubectl apply -f hpa.yaml
```

## Step 6 — Verify Deployment

```bash
kubectl get all -n banking
kubectl get ingress -n banking
kubectl get hpa -n banking
kubectl logs -f deployment/frontend-service -n banking
```

## Step 7 — Access the Application

```bash
# Get Application Gateway public IP
kubectl get ingress banking-ingress -n banking -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
# Or from Terraform output:
terraform output app_gateway_public_ip
```
Open browser: `http://<APP_GATEWAY_PUBLIC_IP>/`

---

## Azure DevOps CI/CD Setup

1. Import both pipeline YAML files into Azure DevOps
2. Create variable groups per `pipelines/variable-groups.md`
3. Create service connections (ACR Docker + AKS Kubernetes)
4. Run CI pipeline first — triggers automatically on push to `main`
5. CD pipeline triggers automatically after CI succeeds

---

## Security

- All secrets in **Azure Key Vault** (zero secrets in code or YAML)
- AKS uses **system-assigned managed identity**
- Containers run as **non-root** (UID 1001)
- App Gateway **WAF v2** with OWASP 3.2 rules
- Network Security Groups restrict inter-subnet traffic
- PostgreSQL accessible only via **private endpoint** from AKS subnet

## Scaling

- **HPA** on all three services (Transaction: 2-10 pods, others: 2-5 pods)
- **Cluster Autoscaler** on AKS user node pool (2-10 nodes)
- Scale trigger: 60-70% CPU utilization

## Monitoring

- **Azure Log Analytics** — centralized logs from all containers
- **Container Insights** — pod/node metrics dashboards
- **Spring Boot Actuator** — `/actuator/health`, `/actuator/prometheus`

---

*Generated for Azure cloud deployment — enterprise production standards.*
