# Price and Offer Validation Logic

This document describes how pricing structures, promotional discounts, effective negotiation bases, and safety floor limits are calculated across the frontend, backend services, and JADE agents.

---

## Price Classifications

A product in AuraMarket contains three pricing parameters in the database:
1. **Original Catalog Price (`prix`)**: The base catalog price defined by the seller during product creation.
2. **Active Offer Price (`prixOffre`)**: A temporary promotional price generated when an offer (discount) is active on the product.
3. **Secret Floor Price (`prixPlancher` / `prixMin`)**: The minimum price the seller is willing to accept. This value is secret and never shown to the buyer.

---

## The Effective Negotiation Base (`prixNegociationBase`)

When a user initiates a negotiation or views a product page, the system computes the **effective negotiation price** (`prixNegociationBase`) which dictates the initial price of the negotiation.

### Formula
$$\text{effectivePrice} = \begin{cases} \text{prixOffre} & \text{if } \text{prixOffre} > 0 \text{ and } \text{prixOffre} < \text{prix} \\ \text{prix} & \text{otherwise} \end{cases}$$

### Code Implementation (`Produit.java`)
```java
@Transient
public double getPrixNegociationBase() {
    if (this.prixOffre != null && this.prixOffre > 0 && this.prixOffre < this.prix) {
        return this.prixOffre;
    }
    return this.prix;
}
```

This transient getter is mapped to `getPrixNegociationBase()` and is used:
* On the frontend details page to initialize negotiation.
* In the frontend `NegotiationService.ajusterNegociation(...)` to set the base price.
* In the `Agents Bridge` HTTP endpoints to dynamically resolve pricing parameters.

---

## Active Offer Detection (`isHasActiveOffer`)

An active offer exists if the product has a promotional price (`prixOffre`) that is strictly greater than 0 and strictly less than the base price (`prix`).

### Code Implementation (`Produit.java`)
```java
@Transient
public boolean isHasActiveOffer() {
    return this.prixOffre != null && this.prixOffre > 0 && this.prixOffre < this.prix;
}
```

The frontend uses this boolean flag to display secondary price markers (e.g., crossing out the original price and highlighting the offer price).

---

## Floor Price Constraints (`prixPlancher` / `prixMin`)

The secret floor price (`prixPlancher`) acts as a hard boundary for offer creation and AI negotiations.

### 1. Offer Creation Check (Seller Dashboard)
Sellers can create new promotional offers by specifying a percentage discount. The frontend verifies that the discounted price does not drop below the secret floor:
```ts
const calculatedPrice = basePrice * (1 - this.newOfferPercentage / 100);
if (calculatedPrice < (this.editProd.prixPlancher || 0)) {
  alert("Erreur: La réduction donne un prix inférieur au prix minimum autorisé.");
  return;
}
```

### 2. Auto Negotiation budget verification
In `dashboard-acheteur.ts`, when a buyer inputs an AUTO target budget, the system checks it against `currentPrixPlancher`:
* If `budget < prixPlancher`, the start is rejected. A system warning is emitted. If repeated 3 times, the negotiation is closed.
* In the `Agents Bridge` Java code, if a request bypasses this check, a fallback guard executes:
```java
if (prixCible < prixPlancher) {
    state.autoInProgress = false;
    state.closed = true;
    state.status = "INVALID_BUDGET";
    return ResponseEntity.ok(Map.of(
        "mode", "AUTO",
        "status", "INVALID_BUDGET",
        "message", "Votre budget est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir."
    ));
}
```

### 3. AgentNegociation Seller Protection
During manual rounds, if the buyer makes an offer $P_{prop}$ that is less than the floor price ($P_{prop} < P_{floor}$), the seller agent enters a **resistance mode**:
* It refuses to make a standard concession.
* It returns a counter-offer computed by slightly decreasing the current price by a tiny percentage (2% to 5% of the remaining margin), but clamping it to $P_{floor}$.
* If the buyer's offer $P_{prop}$ is within an epsilon threshold of the floor ($P_{prop} \le P_{floor} + \epsilon$), the agent accepts the offer immediately to secure the sale (`ACCEPTED_AT_FLOOR`).

---

## Edge Case Behavior Matrix

| Scenario | Condition | Resulting Behavior |
| :--- | :--- | :--- |
| **Budget $\ge$ Base Price** | `budget >= effectivePrice` | The negotiation is accepted immediately on round 1 at the base price or budget price. |
| **Budget $<$ Floor Price** | `budget < prixPlancher` | State set to `INVALID_BUDGET`. Negotiation fails. Logs error message. Closed after 3 attempts. |
| **Fuzzy Price Clamp** | `candidat < prixPlancher` | The candidate price proposed by the seller is clamped to `prixPlancher` (`Math.max(prixPlancher, nouveauPrix)`). |
| **Marginal Range Reach**| `prixActuel - prixPlancher <= epsilon` | The seller is at their absolute limit. The seller halts concessions and waits for the buyer to meet the floor price. |
| **Offer Date Expiry** | `now > dateFin` | The offer automatically invalidates on the frontend. The negotiation base reverts to `prix` instead of `prixOffre`. |

---

## Questions / Uncertainties

* **Negative Floor Price**: Some legacy database entries may have `prixPlancher = 0`. In this case, fallback code inside the bridge calculates a default floor of $60\%$ of the initial price (`prixInitial * 0.6`).
* **Active Promotion Expiration Sync**: The backend databases do not automatically clean up `prixOffre` on the `produits` table when an offer expires in the `offres` table. The frontend invalidates it dynamically, but direct API calls to `/products` might still return the expired `prixOffre` if it was not reset by the seller.

---

## Next AI Assistant Notes

* The primary logic for resolving the effective price helper on the backend is in [Produit.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/product-service/src/main/java/com/auramarket/product/entity/Produit.java#L63-L75).
* See the manual bridge price basis resolution logic in [AgentRestBridge.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/bridge/AgentRestBridge.java#L217-L238).
* See the auto bridge price basis resolution logic in [AgentRestBridge.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/bridge/AgentRestBridge.java#L817-L838).
