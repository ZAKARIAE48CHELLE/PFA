package com.auramarket.agents.strategy;

public class BuyerNegotiationStrategy {

    /**
     * Deterministic buyer negotiation offer formula.
     * - Round 1: offer = prixActuel * 0.72
     * - Round 2+: increase previous offer based on Trend
     * - Clamp with prixCible. Never exceed prixCible.
     */
    public static double calculateNextOffer(
            double prixCible, double prixActuel,
            String sellerTrend, int roundActuel,
            double derniereOffre) {

        double offre;

        if (roundActuel == 1) {
            // Round 1 : toujours agressif à 72% du prix actuel
            offre = prixActuel * 0.72;
            // Si 72% > budget → commencer à 88% du budget
            if (offre >= prixCible) {
                offre = prixCible * 0.88;
            }
        } else {
            // Rounds suivants : monter progressivement
            // mais ne jamais sauter directement au budget
            String trend = sellerTrend != null ? sellerTrend.toUpperCase() : "STABLE";
            double multiplier = switch (trend) {
                case "DECLINING"  -> 1.03;
                case "IMPROVING"  -> 1.07;
                default           -> 1.05;
            };
            offre = derniereOffre * multiplier;
        }

        return roundToNatural(Math.min(offre, prixCible));
    }

    public static double roundToNatural(double price) {
        if (price < 100)  return Math.round(price);
        if (price < 500)  return Math.round(price / 5.0)  * 5.0;
        if (price < 2000) return Math.round(price / 10.0) * 10.0;
        return Math.round(price / 50.0) * 50.0;
    }
}
