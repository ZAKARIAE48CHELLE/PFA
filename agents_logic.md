# Architecture des Agents Intelligents - AuraMarket

Le système AuraMarket repose sur l'interaction d'agents autonomes JADE pour l'optimisation et la négociation des prix. Le projet se compose de trois agents principaux qui interagissent de manière dynamique :

## 1. L'Agent Négociateur (Le fameux "Agent Vendeur" dans le Chat)
**Classe :** `AgentNegociation.java`
**Rôle :** Représenter le vendeur humain lors d'une négociation avec un acheteur. Le vendeur n'intervient jamais lui-même : il définit seulement un prix de base et un prix seuil (`prixMin`), et l'agent s'occupe de faire grimper l'acheteur sans céder trop de terrain.

**Logique Interne :**
*   **Logique Floue (jFuzzyLogic) :** L'agent calcule son taux de "Concession" à partir de trois facteurs : la distance qui le sépare de l'offre du client, le Round de négociation actuel, et la tendance du marché.
*   **Renforcement Comportemental :** L'Agent a une mémoire temporelle sur l'Acheteur :
    *   *Acheteur Coopératif* (il monte son prix à chaque message) => L'Agent le récompense avec un Bonus de concession.
    *   *Acheteur Stagnant* (il maintient son prix 3 fois de suite) => L'Agent détecte un blocage et fait un effort temporaire pour débloquer la vente.
    *   *Acheteur Manipulateur* (il baisse son offre) => L'Agent le punit en lui appliquant un malus restrictif.
*   **Sécurités Absolues :** L'Agent ne vendra **jamais** en dessous de la marge (`prixMin`). S'il arrive à son dernier round, son offre finale sera sèche (le prix minimal) et le système gèlera l'interface.

---

## 2. L'Agent d'Offre (Le Générateur de Remise)
**Classe :** `AgentOffre.java`
**Rôle :** Fixer un prix d'appel intelligent ou de générer des campagnes promotionnelles ciblées ("Flash Sales").

**Logique Interne :**
*   **Formule Logarithmique :** L'agent calcule un "Discount" (Pourcentage de remise) de manière logarithmique, garantissant que les produits très chers reçoivent une remise en pourcentage plus faible mais cohérente en valeur financière.
*   **Ajustement Catégoriel (Cf) :** Selon la catégorie, les marges ne sont pas les mêmes. Si c'est de l'électronique (High Value), le discount plafonne vite (`Cf = 0.8`). Si ce sont des accessoires, il autorise des gros discounts (`Cf = 1.3`).
*   **Analyse du Marché (MarketFactor) :** L'Agent observe les articles similaires publiés par d'autres vendeurs. S'il remarque que la concurrence est moins chère, il s'aligne en modifiant son prix en deçà du marché; et inversement si le marché est onéreux.

---

## 3. L'Agent de Sécurité (L'Auditeur)
**Classe :** `AgentSecurite.java`
**Rôle :** Assurer la santé économique de la plateforme en bloquant les offres extrêmes et les arnaques de saisie.

**Logique Interne :**
*   **Détection d'Anomalie (Red Flags) :** Ce "garde fou" scrute le ratio de déviation entre le prix d'un produit et l'offre tentée.
*   **Règles de blocage :** 
    *   Le prix visé est de 0 ou négatif.
    *   L'écart dépasse le seuil configuré (> 30%).
    *   L'acheteur tente d'offrir moins de 10% de la valeur totale du bien (Lowballing extrême).
    *   Le prix est le double de la valeur initiale (Arnaques éventuelles pour blanchiment). 
*   **Correction :** Si une tentative bascule l'Agent de Sécurité dans le rouge, il rejete la requête de l'acheteur et génère un tableau d'alternatives saines suggérées (ex: -15%, -25% max).
