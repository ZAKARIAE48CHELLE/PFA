# Modélisation Complète du Système AuraMarket

Ce document décrit la modélisation complète de la base de données (entities), des contrôleurs REST, des agents JADE, et des composants frontend du projet AuraMarket. Les nouveaux attributs et fonctions récemment introduits sont identifiés avec le tag **[NEW]**.

---

## 1. Modèle de Données (Entities)

### A. Classe `Utilisateur` (auth-service)
Classe de base pour la gestion de l'authentification avec héritage `JOINED`.

| Attribut | Type | Description |
| :--- | :--- | :--- |
| `id` | `UUID` | Identifiant unique de l'utilisateur |
| `email` | `String` | Email unique de connexion |
| `mdpHash` | `String` | Hash BCrypt du mot de passe |
| `role` | `Role` (Enum) | Rôle de l'utilisateur : `ACHETEUR`, `VENDEUR`, `SUPERVISEUR` |

### B. Classe `Acheteur` (auth-service)
Représente un profil acheteur héritant de `Utilisateur`.

| Attribut | Type | Description |
| :--- | :--- | :--- |
| `historique` | `List<String>` | Liste d'historique de recherche ou catégories consultées |

### C. Classe `Vendeur` (auth-service)
Représente un profil vendeur héritant de `Utilisateur`.

| Attribut | Type | Description |
| :--- | :--- | :--- |
| `scoreReputation` | `float` | Note globale de réputation du vendeur |

### D. Classe `Produit` (product-service)
Représente les articles en vente sur la plateforme AuraMarket.

| Attribut | Type | Description |
| :--- | :--- | :--- |
| `id` | `UUID` | Identifiant unique du produit |
| `titre` | `String` | Titre ou libellé de l'article |
| `description` | `String` | Description détaillée |
| `prix` | `double` | Prix public affiché initial |
| `prixPlancher` | `double` | Prix minimum acceptable en négociation |
| `categorie` | `String` | Catégorie du produit |
| `imageUrl` | `String` | URL de l'image du produit |
| `stock` | `int` | Quantité disponible |
| `prixOffre` | `Double` | Prix réduit si offre spéciale active |
| `statut` | `StatutProduit` (Enum) | Statut : `ACTIF`, `BLOQUE`, `VENDU`, `EN_ATTENTE` |
| `datePublication` | `LocalDateTime` | Date de publication |
| `vendeurId` | `UUID` | Référence du vendeur |

### E. Classe `Offre` (product-service)
Représente des offres promotionnelles spécifiques créées pour un produit ou par un acheteur.

| Attribut | Type | Description |
| :--- | :--- | :--- |
| `id` | `UUID` | Identifiant unique de l'offre |
| `titre` | `String` | Titre de l'offre |
| `description` | `String` | Description de la réduction |
| `prixPropose` | `double` | Prix proposé initialement |
| `prixFinal` | `double` | Prix validé final |
| `statut` | `StatutOffre` (Enum) | Statut : `EN_ATTENTE`, `VALIDEE`, `REJETEE`, `EXPIREE` |
| `dateCreation` | `LocalDateTime` | Date de création |
| `dateExpiration` | `LocalDateTime` | Date de fin de validité |
| `dateDebut` | `LocalDateTime` | Date de début d'effet |
| `dateFin` | `LocalDateTime` | Date de fin d'effet |
| `produitId` | `UUID` | Référence du produit associé |
| `acheteurId` | `UUID` | Référence de l'acheteur initiateur |
| `agentGenere` | `boolean` | Indique si l'offre provient d'une négociation d'agent |
| `pourcentageDiscount` | `double` | Taux de réduction appliqué |

### F. Classe `Negociation` (negotiation-service)
Représente une session de négociation active.

| Attribut | Type | Description |
| :--- | :--- | :--- |
| `id` | `UUID` | Identifiant unique de la négociation |
| `rounds` | `int` | Nombre de rounds de négociation écoulés |
| `prixInitial` | `Double` | Prix d'origine du produit |
| `prixFinal` | `Double` | Prix proposé ou final de l'accord |
| `acheteurId` | `UUID` | Référence de l'acheteur |
| `vendeurId` | `UUID` | Référence du vendeur |
| `produitId` | `UUID` | Référence du produit associé |
| `status` | `String` | Statut : `OPEN`, `ACCEPTED`, `REJECTED`, **`CLOSED` [NEW]** |
| `date` | `LocalDateTime` | Date de création de la session |
| `mode` | `String` | Mode de négociation : `MANUAL` ou `AUTO` |

### G. Classe `MessageNegociation` (negotiation-service)
Messages échangés dans la boîte de dialogue d'une négociation.

| Attribut | Type | Description |
| :--- | :--- | :--- |
| `id` | `UUID` | Identifiant du message |
| `negociationId` | `UUID` | Référence de la négociation associée |
| `sender` | `String` | Émetteur : `ACHETEUR`, `VENDEUR`, `AGENT_ACHETEUR`, `AGENT_VENDEUR`, `SYSTEM` |
| `content` | `String` | Texte du message |
| `price` | `double` | Proposition de prix |
| `timestamp` | `LocalDateTime` | Date d'envoi |
| `seen` | `boolean` | Indicateur de lecture |
| `seenAt` | `LocalDateTime` | Date de lecture |

---

## 2. Endpoints des Microservices Backend

### A. Service d'Authentification (`auth-service`)
- `POST /auth/register` : Inscription d'un nouvel utilisateur
- `POST /auth/login` : Authentification et obtention d'un JWT

### B. Service de Produits (`product-service`)
- `GET /produits` : Liste de tous les produits
- `GET /produits/{id}` : Détail d'un produit
- `POST /produits` : Ajout d'un produit (Vendeur)
- `GET /offres` : Liste de toutes les offres
- `POST /offres` : Création d'une offre promotionnelle

### C. Service de Négociation (`negotiation-service`)
- `GET /negotiations` : Liste de toutes les sessions
- `POST /negotiations` : Création d'une session de négociation
- `GET /negotiations/{id}/messages` : Historique des messages d'une session
- `POST /negotiations/messages` : Ajout d'un nouveau message
- `PATCH /negotiations/messages/{messageId}/seen` : Marquer un message comme lu
- `GET /negotiations/seller/{vendeurId}` : Sessions de négociation affectées à un vendeur
- `POST /negotiations/{id}/accept` : Acceptation formelle de l'offre finale
- **`POST /negotiations/{id}/close` [NEW]** : Clôture de la négociation après 3 tentatives avec un budget invalide
- `PATCH /negotiations/{id}/mode` : Met à jour le mode (`MANUAL`/`AUTO`)
- `DELETE /negotiations/{id}` : Supprime une négociation

---

## 3. Agents Multi-Agents JADE

### A. `AgentRestBridge`
Passerelle REST recevant les requêtes de négociation automatique et démarrant l'Agent Acheteur.
- **`autoNegoStart(payload)` [NEW]** : Effectue une vérification préalable sur le budget. Si le budget max de l'acheteur est inférieur au prix plancher du vendeur, il bloque le démarrage et retourne `INVALID_BUDGET`.

### B. `AgentAcheteur`
Représente l'agent autonome de l'acheteur.
- **`handleAutoNego()` [NEW]** : Valide le budget cible et arrête la négociation si `prixCible < prixPlancher` avec le statut `INVALID_BUDGET`.

### C. `AgentNegociation` (Agent Vendeur)
Calcule les contre-propositions et gère la logique floue de concession.
- **`roundUpToNatural(price)` [NEW]** : Arrondit sans descendre sous le prix plancher.
- **`assertSellerFloor(result, floor)` [NEW]** : Clampe et assure que l'offre finale ne franchit jamais le minimum vendeur.
- **Garde 5 [NEW]** : Clampe au prix minimum si l'acheteur a proposé un prix très bas, mais que le vendeur décide de faire sa concession finale.

---

## 4. Modélisation Frontend Application (Angular)

### A. `NegotiationService`
Service de communication HTTP et de réception temps réel via WebSocket.
- `getNegociations()` : Récupère les sessions actives de l'utilisateur.
- `acceptNegociation(negoId, acceptedPrice)` : Envoie la commande d'acceptation.
- **`closeNegociation(negoId)` [NEW]** : Envoie la commande de clôture de négociation.
- `updateMode(negoId, mode)` : Enregistre le choix du mode de négo.
- `startAcheteurNegoAuto(nego, target, prixPlancher, sessionId)` : Démarre le flux automatique.

### B. `DashboardAcheteurComponent`
Contrôleur de l'interface utilisateur de négociation côté acheteur.
- **`hasAutoNegoRun()` [NEW]** : Détermine si une négociation automatique a déjà démarré avec succès (exclut les messages d'avertissement de budget).
- **`startAutoNego()` [NEW]** :
  - Valide localement si le budget est inférieur au prix plancher.
  - Compte le nombre d'essais invalides en cours de session.
  - Déclenche `closeNegociation()` si le nombre d'essais invalides atteint 3.
- **`handleAutoResult()` [NEW]** : Intercepte les retours d'API et met à jour le compteur d'essais erronés pour clore la négociation si nécessaire.
