.PHONY: help build push deploy validate rollback clean test lint

# Default target
help:
	@echo "Available commands:"
	@echo "  build       - Build Docker image"
	@echo "  push        - Push Docker image to registry"
	@echo "  deploy      - Deploy to environment"
	@echo "  validate    - Validate deployment"
	@echo "  rollback    - Rollback deployment"
	@echo "  clean       - Clean up Docker resources"
	@echo "  test        - Run tests"
	@echo "  lint        - Run linting"
	@echo "  dev         - Start development environment"
	@echo "  staging     - Deploy to staging"
	@echo "  production  - Deploy to production"
	@echo "  help        - Show this help"

# Configuration
APP_NAME ?= app
REGISTRY ?= your-registry
TAG ?= latest
ENVIRONMENT ?= staging

# Build and push
build:
	./scripts/build-and-push.sh $(TAG) $(REGISTRY)

push: build

# Deployment
deploy:
	./scripts/blue-green-deploy.sh $(ENVIRONMENT) $(TAG)

validate:
	./scripts/validate-deployment.sh $(ENVIRONMENT) 300

rollback:
	./scripts/rollback.sh quick $(ENVIRONMENT)

# Environment-specific commands
dev:
	docker-compose up -d

staging:
	$(MAKE) deploy ENVIRONMENT=staging

production:
	$(MAKE) deploy ENVIRONMENT=production

# Testing and quality
test:
	npm test

lint:
	npm run lint

# Cleanup
clean:
	docker-compose down -v
	docker system prune -f
	docker volume prune -f

# Development workflow
dev-build:
	docker-compose build

dev-logs:
	docker-compose logs -f app

dev-restart:
	docker-compose restart app

# Database operations
db-backup:
	kubectl exec -it deployment/postgres -n $(APP_NAME)-$(ENVIRONMENT) -- \
		pg_dump -U appuser app | gzip > backup-$(shell date +%Y%m%d-%H%M%S).sql.gz

db-restore:
	@read -p "Enter backup file: " backup; \
		kubectl exec -i deployment/postgres -n $(APP_NAME)-$(ENVIRONMENT) -- \
			gunzip -c $$backup | psql -U appuser app

# Monitoring
logs:
	kubectl logs -n $(APP_NAME)-$(ENVIRONMENT) deployment/$(APP_NAME)-deployment -f

top:
	kubectl top pods -n $(APP_NAME)-$(ENVIRONMENT)

status:
	kubectl get pods,services,ingress -n $(APP_NAME)-$(ENVIRONMENT)

# Security
scan:
	trivy image $(REGISTRY)/$(APP_NAME):$(TAG)

# CI/CD helpers
ci-test:
	$(MAKE) lint
	$(MAKE) test

ci-build:
	$(MAKE) build

ci-deploy-staging:
	$(MAKE) staging
	$(MAKE) validate ENVIRONMENT=staging

ci-deploy-production:
	$(MAKE) production
	$(MAKE) validate ENVIRONMENT=production

# Advanced operations
scale:
	@read -p "Enter number of replicas: " replicas; \
		kubectl scale deployment $(APP_NAME)-deployment --replicas=$$replicas -n $(APP_NAME)-$(ENVIRONMENT)

restart:
	kubectl rollout restart deployment/$(APP_NAME)-deployment -n $(APP_NAME)-$(ENVIRONMENT)

history:
	helm history $(APP_NAME) -n $(APP_NAME)-$(ENVIRONMENT)

# Debugging
debug-pod:
	@read -p "Enter pod name: " pod; \
		kubectl exec -it $$pod -n $(APP_NAME)-$(ENVIRONMENT) -- /bin/sh

debug-service:
	@read -p "Enter service name: " service; \
		kubectl port-forward -n $(APP_NAME)-$(ENVIRONMENT) service/$$service 8080:80 &

# Maintenance
maintenance-on:
	kubectl patch deployment $(APP_NAME)-deployment -n $(APP_NAME)-$(ENVIRONMENT) -p \
		'{"spec":{"template":{"spec":{"containers":[{"name":"app","env":[{"name":"MAINTENANCE_MODE","value":"true"}]}]}}}}'

maintenance-off:
	kubectl patch deployment $(APP_NAME)-deployment -n $(APP_NAME)-$(ENVIRONMENT) -p \
		'{"spec":{"template":{"spec":{"containers":[{"name":"app","env":[{"name":"MAINTENANCE_MODE","value":"false"}]}]}}}}'