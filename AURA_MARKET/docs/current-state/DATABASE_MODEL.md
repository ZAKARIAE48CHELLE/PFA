# Database Model and Entities Schema

This document details the PostgreSQL database tables, entities, mappings, data types, and relationships implemented in the AuraMarket microservices.

---

## Database Schema Partitioning

AuraMarket uses **PostgreSQL 15-alpine** running on port `5433` (external mapping). The system initializes 4 separate databases:
* `auramarket_auth`
* `auramarket_product`
* `auramarket_negotiation`
* `auramarket_audit`

*Note: Since the databases are isolated, relational foreign keys (FK) between tables in different databases (e.g. `messages_negociation` referencing `produit_id` or `vendeur_id`) are maintained logically in the Spring Boot service layers rather than enforced via database constraints.*

---

## 1. Authentication Database (`auramarket_auth`)

Contains the user account tables. Uses the JPA `JOINED` inheritance strategy.

```
          +-----------------------+
          |     utilisateurs      |
          |  (Base User Table)    |
          +-----------+-----------+
                      |
           +----------+----------+
           |                     |
           v                     v
    +------+------+       +------+------+
    |  acheteurs  |       |  vendeurs   |
    | (Buyer Sub) |       | (Seller Sub)|
    +-------------+       +-------------+
```

### Table: `utilisateurs`
* **id**: `UUID` (PK, generated via UUID strategy)
* **email**: `VARCHAR(255)` (Unique, Not Null)
* **mdp_hash**: `VARCHAR(255)` (Not Null, stores BCrypt hashes)
* **role**: `VARCHAR(50)` (Not Null, Enum: `SUPERVISEUR`, `VENDEUR`, `ACHETEUR`)

### Table: `acheteurs`
* **id**: `UUID` (PK, FK referencing `utilisateurs.id`)
* **historique**: List collection of `VARCHAR(255)` entries mapped via Hibernate `@ElementCollection` into a helper table `acheteur_historique(acheteur_id, historique)`.

### Table: `vendeurs`
* **id**: `UUID` (PK, FK referencing `utilisateurs.id`)
* **score_reputation**: `FLOAT` (Stores reputation rating between 1.0 and 5.0)

---

## 2. Product Database (`auramarket_product`)

Contains catalog items, promotions, and reviews.

### Table: `produits`
* **id**: `UUID` (PK)
* **titre**: `VARCHAR(255)` (Not Null)
* **description**: `TEXT`
* **prix**: `DOUBLE PRECISION` (Original catalog price)
* **prix_min**: `DOUBLE PRECISION` (Secret floor price, mapped to Java attribute `prixPlancher`)
* **categorie**: `VARCHAR(255)`
* **image_url**: `TEXT` (Base64 data or external URL string)
* **stock**: `INTEGER` (Default `0`)
* **prix_offre**: `DOUBLE PRECISION` (Active offer price, Nullable)
* **statut**: `VARCHAR(50)` (Enum: `ACTIF`, `BLOQUE`, `VENDU`, `EN_ATTENTE`)
* **date_publication**: `TIMESTAMP` (Default `now()`)
* **vendeur_id**: `UUID` (Reference to `vendeurs.id` in auth database)

### Table: `commentaires`
* **id**: `UUID` (PK)
* **produit_id**: `UUID` (Reference to `produits.id`)
* **texte**: `TEXT`
* **note**: `INTEGER` (Rating 1 to 5)
* **date_publication**: `TIMESTAMP`
* **auteur_id**: `UUID` (Reference to `utilisateurs.id`)

### Table: `offres`
* **id**: `UUID` (PK)
* **titre**: `VARCHAR(255)`
* **description**: `TEXT`
* **prix_propose**: `DOUBLE PRECISION`
* **prix_final**: `DOUBLE PRECISION`
* **statut**: `VARCHAR(50)` (Enum: `EN_ATTENTE`, `VALIDEE`, `REJETEE`, `EXPIREE`)
* **date_creation**: `TIMESTAMP`
* **date_expiration**: `TIMESTAMP`
* **date_debut**: `TIMESTAMP`
* **date_fin**: `TIMESTAMP`
* **pourcentage_discount**: `DOUBLE PRECISION` (Discount rate between 1 and 99%)
* **produit_id**: `UUID` (Reference to `produits.id`)
* **acheteur_id**: `UUID` (Reference to `acheteurs.id`)
* **agent_genere**: `BOOLEAN` (Default `false`, true if created by the JADE AgentOffre)

### Table: `commandes`
* **id**: `UUID` (PK)
* **reference**: `VARCHAR(255)` (Unique, Not Null)
* **offre_id**: `UUID` (Nullable, references `offres.id`)
* **acheteur_id**: `UUID` (References `acheteurs.id`)
* **vendeur_id**: `UUID` (References `vendeurs.id`)
* **produit_id**: `UUID` (References `produits.id`)
* **prix_final**: `DOUBLE PRECISION`
* **statut**: `VARCHAR(50)` (Enum: `EN_ATTENTE_PAIEMENT`, `PAYEE`, `EXPIREE`, `ANNULEE`)
* **date_commande**: `TIMESTAMP`
* **date_expiration**: `TIMESTAMP` (Calculated as `date_commande + 24 hours`)
* **paiement_id**: `UUID` (Nullable, references payment registry)
* **quantite**: `INTEGER` (Default `1`)

### Table: `paiements`
* **id**: `UUID` (PK)
* **commande_id**: `UUID` (References `commandes.id`)
* **montant**: `DOUBLE PRECISION`
* **methode**: `VARCHAR(50)` (Enum: `CARTE`, `VIREMENT`, `PAYPAL`, `CRYPTO`)
* **statut**: `VARCHAR(50)` (Enum: `EN_COURS`, `CONFIRME`, `ECHOUE`, `REMBOURSE`)
* **reference**: `VARCHAR(255)` (Unique, Not Null)
* **date_paiement**: `TIMESTAMP`
* **date_confirmation**: `TIMESTAMP` (Nullable)

---

## 3. Negotiation Database (`auramarket_negotiation`)

Contains active negotiation state records and chat message logs.

### Table: `negociations`
* **id**: `UUID` (PK)
* **acheteur_id**: `UUID` (References `acheteurs.id`)
* **vendeur_id**: `UUID` (References `vendeurs.id`)
* **produit_id**: `UUID` (References `produits.id`)
* **rounds**: `INTEGER` (Total rounds consumed)
* **prix_initial**: `DOUBLE PRECISION` (The negotiation base price)
* **prix_final**: `DOUBLE PRECISION` (Latest proposed price or accepted price)
* **status**: `VARCHAR(50)` (Enum: `OPEN`, `ACCEPTED`, `REJECTED`, `CLOSED`)
* **date**: `TIMESTAMP` (Default `now()`)
* **mode**: `VARCHAR(50)` (Enum: `AUTO`, `MANUAL`)

### Table: `messages_negociation`
* **id**: `UUID` (PK)
* **negociation_id**: `UUID` (References `negociations.id`)
* **sender**: `VARCHAR(50)` (Enum: `ACHETEUR`, `VENDEUR`, `AGENT_ACHETEUR`, `AGENT_VENDEUR`, `SYSTEM`)
* **content**: `TEXT` (Chat message body)
* **price**: `DOUBLE PRECISION` (Current proposed price in this message round, 0 if it is a general chat message)
* **timestamp**: `TIMESTAMP` (Default `now()`)
* **seen**: `BOOLEAN` (Default `false`, true if the receiver read the message)
* **seen_at**: `TIMESTAMP` (Nullable)

---

## 4. Audit Database (`auramarket_audit`)

Contains audit logs and system telemetry.

### Table: `audits`
* **id**: `UUID` (PK)
* **type**: `VARCHAR(255)` (e.g., `PRODUCT_CREATE`, `PRODUCT_UPDATE`)
* **severite**: `VARCHAR(50)` (Enum: `INFO`, `WARNING`, `CRITICAL`)
* **message**: `VARCHAR(1000)`
* **agent_source**: `VARCHAR(255)` (e.g. `ProductService`)

### Table: `system_errors`
* **id**: `VARCHAR(255)` (PK)
* **service**: `VARCHAR(255)` (Not Null, e.g. `agents-bridge`)
* **error_type**: `VARCHAR(255)` (Not Null, e.g. `JADE_ERROR`, `LLM_ERROR`)
* **message**: `VARCHAR(1000)` (Not Null)
* **stack_trace**: `TEXT` (Nullable exception trace)
* **created_at**: `TIMESTAMP` (Default `now()`)
* **resolved**: `BOOLEAN` (Default `false`)
* **negociation_id**: `VARCHAR(255)`
* **user_id**: `VARCHAR(255)`
* **produit_id**: `VARCHAR(255)`
* **agent_name**: `VARCHAR(255)`
* **severity**: `VARCHAR(50)` (Default `MEDIUM`, Enum: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`)
* **duration_ms**: `BIGINT` (Transaction execution time in milliseconds)
* **payload**: `TEXT` (Raw request parameters)
* **endpoint**: `VARCHAR(255)`

---

## Questions / Uncertainties

* **UUID Mapping Conflict**: Some tables in `init-db.sql` use standard primary keys. Hibernate relies on `GenerationType.UUID` annotations. If Hibernate's configuration fails to match the pre-seeded DB schemas, ID conflicts may occur.
* **Cascade Delete**: When a product is deleted, cascades are managed in the code service layer. If `deleteProduit` is called, related offers are deleted, but negotiations in the `auramarket_negotiation` database might remain orphaned, causing search page crashes when resolving products.

---

## Next AI Assistant Notes

* The initialization scripts are defined in [init-db.sql](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/init-db.sql).
* Look at entity definitions in:
  * [Produit.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/product-service/src/main/java/com/auramarket/product/entity/Produit.java)
  * [Negociation.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/negotiation-service/src/main/java/com/auramarket/negotiation/entity/Negociation.java)
  * [SystemError.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/audit-service/src/main/java/com/auramarket/audit/entity/SystemError.java)
