# API Endpoints Catalog

This document registers all important REST API endpoints exposed by the API Gateway and resolved across the internal microservices.

---

## 1. Authentication Service (`auth-service`)
All requests route through `/auth/**` via port `8080`.

### A. Login User
* **Method & Path**: `POST /auth/login`
* **Request Body**:
  ```json
  {
    "email": "acheteur@auramarket.com",
    "mdp": "<mot de passe du compte>"
  }
  ```
* **Response Body**:
  ```json
  {
    "token": "eyJhbGciOiJIUzI1NiIsIn...",
    "id": "a0000000-0000-0000-0000-000000000003",
    "email": "acheteur@auramarket.com",
    "role": "ACHETEUR"
  }
  ```

### B. Register User
* **Method & Path**: `POST /auth/register`
* **Request Body**:
  ```json
  {
    "email": "newuser@example.com",
    "password": "securepassword",
    "role": "ACHETEUR",
    "scoreReputation": 5.0
  }
  ```
* **Response Body**: Returns the created user object metadata.

---

## 2. Product Service (`product-service`)
Routes via `/products/**`, `/offers/**`, or `/commandes/**` on port `8080`.

### A. Fetch Products (Search & Filter)
* **Method & Path**: `GET /products`
* **Query Parameters**:
  * `search` (Optional text search)
  * `category` (Optional category filter)
  * `priceMin` (Optional minimum price filter)
  * `priceMax` (Optional maximum price filter)
* **Response Body**:
  ```json
  [
    {
      "id": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
      "titre": "iPhone 15 Pro Max",
      "description": "256GB space black",
      "prix": 15000.0,
      "prixPlancher": 12000.0,
      "categorie": "Smartphones",
      "imageUrl": "data:image/png;base64...",
      "stock": 10,
      "prixOffre": 14000.0,
      "statut": "ACTIF",
      "datePublication": "2026-06-16T12:00:00",
      "vendeurId": "a0000000-0000-0000-0000-000000000002"
    }
  ]
  ```

### B. Create Promotional Offer
* **Method & Path**: `POST /offers`
* **Request Body**:
  ```json
  {
    "produitId": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
    "prixPropose": 14000.0,
    "prixFinal": 14000.0,
    "pourcentageDiscount": 6.67,
    "statut": "VALIDEE",
    "titre": "Offre Spéciale",
    "description": "Promo d'été",
    "dateDebut": "2026-06-16T12:00:00",
    "dateFin": "2026-06-30T12:00:00"
  }
  ```
* **Response Body**: Returns the created `Offre` object.

### C. Create Checkout Order
* **Method & Path**: `POST /commandes`
* **Request Body**:
  ```json
  {
    "reference": "CMD-20260616-XYZ",
    "offreId": null,
    "acheteurId": "a0000000-0000-0000-0000-000000000003",
    "vendeurId": "a0000000-0000-0000-0000-000000000002",
    "produitId": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
    "prixFinal": 14000.0,
    "statut": "EN_ATTENTE_PAIEMENT",
    "quantite": 1
  }
  ```
* **Response Body**: Returns the created `Commande` object.

---

## 3. Negotiation Service (`negotiation-service`)
Routes via `/negotiations/**` on port `8080`.

### A. Initiate Negotiation Session
* **Method & Path**: `POST /negotiations`
* **Request Body**:
  ```json
  {
    "produitId": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
    "acheteurId": "a0000000-0000-0000-0000-000000000003",
    "vendeurId": "a0000000-0000-0000-0000-000000000002",
    "rounds": 0,
    "prixInitial": 14000.0,
    "prixFinal": 14000.0
  }
  ```
* **Response Body**:
  ```json
  {
    "id": "d3b07384-d113-4e4a-9c78-cf526315e123",
    "rounds": 0,
    "prixInitial": 14000.0,
    "prixFinal": 14000.0,
    "acheteurId": "a0000000-0000-0000-0000-000000000003",
    "vendeurId": "a0000000-0000-0000-0000-000000000002",
    "produitId": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
    "status": "OPEN",
    "date": "2026-06-16T15:00:00",
    "mode": null
  }
  ```

### B. Accept Offer
* **Method & Path**: `POST /negotiations/{id}/accept`
* **Request Body**:
  ```json
  {
    "acceptedPrice": 13500.0
  }
  ```
* **Response Body**: Returns the updated `Negociation` object with status `ACCEPTED`.

---

## 4. Agents Bridge Service (`agents-bridge`)
Routes via `/agent/**` on port `8080`.

### A. Manual Negotiation Message (Seller Agent)
* **Method & Path**: `POST /agent/nego/manual`
* **Request Body**: Represents current state parameters and the buyer's proposal:
  ```json
  {
    "negociationId": "d3b07384-d113-4e4a-9c78-cf526315e123",
    "produitId": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
    "prixInitial": 14000.0,
    "prixActuel": 14000.0,
    "prixMin": 12000.0,
    "prixPropose": 13000.0,
    "roundActuel": 1,
    "roundsMax": 5,
    "historiqueOffres": []
  }
  ```
* **Response Body**:
  ```json
  {
    "mode": "MANUAL",
    "status": "COUNTER_OFFER",
    "message": "Le vendeur propose 13600.00 MAD.",
    "prixPropose": 13000.0,
    "prixVendeur": 13600.0,
    "prixAffiche": 13600.0,
    "accordTrouve": false,
    "isFinalOffer": false,
    "roundActuel": 1,
    "roundsMax": 5
  }
  ```

### B. Auto Negotiation Start
* **Method & Path**: `POST /agent/nego/auto/start`
* **Request Body**: Contains budget targets and floor parameters.
* **Response Body**: Returns the final status and round-by-round trace (refer to [NEGOTIATION_SYSTEM.md](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/docs/current-state/NEGOTIATION_SYSTEM.md)).

### C. Chatbot widget Navigation
* **Method & Path**: `POST /agent/chat/navigate`
* **Request Body**:
  ```json
  {
    "sessionId": "session_a1b2c3",
    "message": "Je cherche un iphone sous 10000 MAD",
    "userId": "a0000000-0000-0000-0000-000000000003"
  }
  ```
* **Response Body**:
  ```json
  {
    "type": "PRODUCTS_FOUND",
    "reponse": "Oui, j'ai trouvé des produits correspondants à votre budget de 10000 MAD.",
    "produits": [
      {
        "id": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
        "titre": "iPhone 15 Pro Max",
        "prix": 9500.0,
        "imageUrl": "data:image/png...",
        "categorie": "Smartphones"
      }
    ]
  }
  ```

---

## 5. Audit Service (`audit-service`)
Routes via `/audits/**` on port `8080`.

### A. Fetch Audits
* **Method & Path**: `GET /audits`
* **Response Body**: Returns a list of audit records containing `type`, `severite` (INFO, WARNING, CRITICAL), `message`, and `agentSource`.

### B. Fetch System Errors
* **Method & Path**: `GET /audits/errors`
* **Response Body**: Returns a list of unresolved system errors for JADE or service diagnostic tracing.

---

## Questions / Uncertainties

* **Swagger / OpenAPI Documentation**: The codebase lacks Swagger/OpenAPI annotations. Endpoints are documented manually based on Controller mapping configurations.
* **Request Header propagation**: In some internal endpoints, authentication relies on header extraction. Headers must be passed explicitly in HTTP options when initiating connections directly bypass the API gateway.

---

## Next AI Assistant Notes

* The primary gateway path predicate configurations are defined in [application.yml](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/api-gateway/src/main/resources/application.yml).
* To trace security verification middleware, inspect the gateway predicates or spring security class configs within each microservice module.
