package com.auramarket.negotiation.controller;

import com.auramarket.negotiation.entity.Negociation;
import com.auramarket.negotiation.entity.MessageNegociation;
import com.auramarket.negotiation.service.NegociationService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.Payload;
import org.springframework.messaging.handler.annotation.SendTo;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/negotiations")
public class NegociationController {

    @Autowired
    private NegociationService negociationService;

    @GetMapping
    public ResponseEntity<List<Negociation>> getAllNegociations() {
        return ResponseEntity.ok(negociationService.getAllNegociations());
    }

    @PostMapping
    public ResponseEntity<?> createNegociation(@RequestBody Negociation negociation) {
        try {
            return ResponseEntity.ok(negociationService.createNegociation(negociation));
        } catch (org.springframework.dao.DataIntegrityViolationException e) {
            return ResponseEntity.status(409).body(java.util.Map.of("error", "Une négociation est déjà en cours pour ce produit."));
        } catch (Exception e) {
            return ResponseEntity.status(500).body(java.util.Map.of("error", "Erreur lors de l'initiation de la négociation."));
        }
    }

    @GetMapping("/{id}/messages")
    public ResponseEntity<List<MessageNegociation>> getMessages(@PathVariable java.util.UUID id) {
        return ResponseEntity.ok(negociationService.getMessages(id));
    }

    @PostMapping("/messages")
    public ResponseEntity<MessageNegociation> saveMessage(@RequestBody MessageNegociation message) {
        return ResponseEntity.ok(negociationService.saveMessage(message));
    }

    @MessageMapping("/chat")
    public void processMessage(@Payload MessageNegociation message) {
        negociationService.saveMessage(message);
    }

    @PatchMapping("/messages/{messageId}/seen")
    public ResponseEntity<MessageNegociation> markAsSeen(@PathVariable java.util.UUID messageId) {
        return ResponseEntity.ok(negociationService.markAsSeen(messageId));
    }

    @GetMapping("/seller/{vendeurId}")
    public ResponseEntity<List<Negociation>> getSellerNegociations(@PathVariable java.util.UUID vendeurId) {
        return ResponseEntity.ok(negociationService.getNegociationsByVendeurId(vendeurId));
    }

    @PostMapping("/{id}/accept")
    public ResponseEntity<Negociation> acceptNegociation(
            @PathVariable java.util.UUID id, 
            @RequestBody java.util.Map<String, Object> payload) {
        double acceptedPrice = ((Number) payload.get("acceptedPrice")).doubleValue();
        return ResponseEntity.ok(negociationService.acceptNegociation(id, acceptedPrice));
    }

    @PostMapping("/{id}/close")
    public ResponseEntity<Negociation> closeNegociation(@PathVariable java.util.UUID id) {
        return ResponseEntity.ok(negociationService.closeNegociation(id));
    }

    @PatchMapping("/{id}/mode")
    public ResponseEntity<Negociation> updateMode(
            @PathVariable java.util.UUID id,
            @RequestBody java.util.Map<String, String> payload) {
        String mode = payload.get("mode");
        return ResponseEntity.ok(negociationService.updateMode(id, mode));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> deleteNegociation(@PathVariable java.util.UUID id) {
        negociationService.deleteNegociation(id);
        return ResponseEntity.noContent().build();
    }
}
