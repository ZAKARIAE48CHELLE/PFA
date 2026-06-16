# Angular Frontend Navigation and Application Flows

This document details the Angular 17+ features, components, routing paths, data flows, and dashboard interactions.

---

## Component Architecture

AuraMarket uses **standalone components** with `CommonModule`, `FormsModule`, and `RouterModule` imported directly in each component view.

```
                  +-----------------------------------+
                  |      app.routes.ts Routing        |
                  +-----+---------+---------+---------+
                        |         |         |
     /list-produit      |         | /detail-produit/{id}
     v                  v         v         v
+------------------+  +-------------+  +-------------+
|   ListProduit    |  |DetailProduit|  |    Cart     |
| (Search & Filter)|  |             |  | & Checkout  |
+------------------+  +------+------+  +-------------+
                             |
                             | Initiate Nego
                             v
                 +-----------------------+
                 |       /dashboard      |
                 | (Resolves to role view)|
                 +-----+-----------+-----+
                       |           |
            Buyer Role |           | Seller Role
                       v           v
          +------------+--+     +--+------------+
          |DashboardBuyer  |     | SellerDash    |
          |Manual/Auto UI |     | KPIs & Stock  |
          +---------------+     +---------------+
```

---

## 1. Product Listing and Search Flow
* **Path**: `/list-produit`
* **Service**: `ProductService` (`getProduits(category)`)
* **Behavior**:
  1. Displays the grid of active products.
  2. Offers category navigation tabs.
  3. Includes search input field.
  4. Triggers `productService.searchProducts(search, category, priceMin, priceMax)` which communicates with the backend search engine.
  5. Crosses out original prices if an offer discount is active.

---

## 2. Product Detail and Nego Initiation Flow
* **Path**: `/detail-produit/:id`
* **Component**: `DetailProduit`
* **Behavior**:
  1. Loads details from `ProductService.getProduitById(id)`.
  2. Fetches active promotional offers using `ProductService.getOffresByProduit(id)`.
  3. Checks if an active offer exists and is valid in time (`isOfferActive()`). If yes, sets `produit.prixOffre` to the promotion price.
  4. **Initiate Negotiation**:
     * Calculates `prixNegociationBase = prixOffre (if active) else prix`.
     * Sends `createNegociation` payload containing `produitId`, `acheteurId`, `vendeurId`, `rounds = 0`, and `prixInitial = prixNegociationBase`.
     * Creates and saves the initial greeting message.
       * If product has active offer: `"Le prix actuel du produit est {prixOffre} MAD au lieu de {prix}. Quel prix souhaitez-vous proposer ?"`
       * Otherwise: `"Bonjour ! Je suis l'agent en charge de ce produit. Quel prix souhaiteriez-vous proposer ?"`
     * Navigates the user to `/dashboard` (which points to `DashboardAcheteurComponent` for buyer accounts).

---

## 3. Buyer Dashboard and Negotiation Flow
* **Path**: `/dashboard`
* **Component**: `DashboardAcheteurComponent`
* **Behavior**:
  1. Loads the buyer's negotiations list and filters them by selection (`ALL`, `OPEN`, `ACCEPTED`, `CLOSED`).
  2. Selecting a negotiation connects to two JADE WebSockets:
     * `/topic/negotiation/{negoId}`: Receives incoming chat messages in real time.
     * `/topic/negotiation/{negoId}/seen`: Receives notifications when messages are marked as read.
     * `/topic/user/{userId}/notifications`: Receives toast notification popups when a new chat starts in the background or a new message arrives from another session.
  3. **MANUAL Tab**:
     * The buyer enters a price proposal.
     * Clicks "Envoyer".
     * Calls `NegotiationService.saveMessage(...)`.
     * The server automatically pushes the message to both client dashboards via WebSockets without page reload.
  4. **AUTO Tab**:
     * The buyer inputs their target budget limit.
     * Clicks "Lancer négociation automatique".
     * Checks budget threshold limit (`budget >= prixPlancher`). If invalid, generates an error. After 3 invalid budget warnings, closes the negotiation.
     * If valid, POSTs to `/agent/nego/auto/start`.
     * Renders round transitions by adding `AGENT_ACHETEUR` and `AGENT_VENDEUR` message bubbles sequentially using `setTimeout` offsets.
     * Updates the status once finished. If successful, accepts the negotiation, locks the final price, and allows the buyer to add the product to their cart.

---

## 4. Seller Dashboard Flow
* **Path**: `/seller-dashboard`
* **Component**: `SellerDashboardComponent`
* **Behavior**:
  1. Displays overall revenue metrics and interactive charts using `ng2-charts` (category distribution, stock counts, top-selling items).
  2. **Inventory Management**:
     * Add/Edit products.
     * Manage promotions (offres) by specifying discount percentages.
     * Enforces safety validations (discount price must not drop below the product's secret `prixPlancher`).
     * Calls JADE `AgentSecurite` to check the promotion. If flagged as suspect, displays alternative pricing suggestions.
     * Initiates JADE `AgentOffre` to suggest an optimal promotion price.
  3. **Negotiations Manager**:
     * Lists active negotiations for the seller's products with status filtering (`ALL`, `OPEN`, `ACCEPTED`, `CLOSED`).
     * Real-time chat integration via WebSockets. Allows the seller to manually accept a buyer's offer or respond with a counter-offer.

---

## 5. Supervisor and Diagnostic Dashboard Flow
* **Path**: `/supervisor-dashboard`
* **Component**: `SupervisorDashboardComponent`
* **Behavior**:
  1. View audit logs, seller revenue breakdowns, and severities.
  2. Manage user accounts (CRUD on users, email settings, roles, and reputation ratings).
  3. **Errors Dashboard** (`/errors-dashboard`):
     * Real-time system errors monitor.
     * Subscribes to WebSockets topic `/topic/errors`.
     * Plays a high-pitch warning beep sound and pushes a transient red alert toast message when a new JADE or microservice error is published.
     * Allows the supervisor to mark errors as resolved.

---

## Questions / Uncertainties

* **Cart Price Expiry**: If a buyer adds a negotiated product to their cart (`prixNegocie` stored in local storage) but delays checkout, there is no verification checking if the negotiation session has expired or has been deleted by the seller in the meantime.
* **WebSocket Disconnection Reconnects**: The Stomp client attempts reconnection in case of dropouts, but some unread notification telemetry counts might sync out of order if the user switches active chat sessions during the connection drop.

---

## Next AI Assistant Notes

* Navigation paths and Guards are defined in [app.routes.ts](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/frontend/src/app/app.routes.ts).
* Review the WebSocket subscriptions and message handler methods in [dashboard-acheteur.ts](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/frontend/src/app/features/dashboard-acheteur/dashboard-acheteur.ts#L202-L236) and [seller-dashboard.ts](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/frontend/src/app/features/seller-dashboard/seller-dashboard.ts#L288-L315).
