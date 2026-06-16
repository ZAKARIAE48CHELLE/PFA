package com.auramarket.negotiation.service;

import com.auramarket.negotiation.entity.Negociation;
import com.auramarket.negotiation.entity.MessageNegociation;
import com.auramarket.negotiation.repository.NegociationRepository;
import com.auramarket.negotiation.repository.MessageNegociationRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.messaging.simp.SimpMessagingTemplate;
import java.time.LocalDateTime;

import java.util.List;
import java.util.UUID;

@Service
public class NegociationService {

    @Autowired
    private NegociationRepository negociationRepository;

    @Autowired
    private MessageNegociationRepository messageRepository;

    @Autowired
    private SimpMessagingTemplate messagingTemplate;

    public List<Negociation> getAllNegociations() {
        return negociationRepository.findAll();
    }

    public List<MessageNegociation> getMessages(UUID negociationId) {
        return messageRepository.findByNegociationIdOrderByTimestampAsc(negociationId);
    }

    public List<Negociation> getNegociationsByVendeurId(UUID vendeurId) {
        return negociationRepository.findByVendeurId(vendeurId);
    }

    private void notifyUser(UUID userId, String type, String message, UUID negoId) {
        if (userId != null) {
            java.util.Map<String, Object> payload = java.util.Map.of(
                "type", type,
                "message", message,
                "negociationId", negoId != null ? negoId.toString() : ""
            );
            messagingTemplate.convertAndSend("/topic/user/" + userId + "/notifications", payload);
        }
    }

    public Negociation createNegociation(Negociation negociation) {
        Negociation saved = negociationRepository.save(negociation);
        messageRepository.save(new MessageNegociation(
            saved.getId(), 
            "SYSTEM", 
            "La négociation a commencé.", 
            saved.getPrixFinal() != null ? saved.getPrixFinal() : 0.0
        ));
        
        notifyUser(saved.getVendeurId(), "NEW_CONVO", "Nouvelle négociation commencée pour votre produit.", saved.getId());
        notifyUser(saved.getAcheteurId(), "NEW_CONVO", "Votre négociation a été créée avec succès.", saved.getId());
        
        return saved;
    }

    public Negociation acceptNegociation(UUID id, double acceptedPrice) {
        Negociation n = negociationRepository.findById(id).orElseThrow(() -> new RuntimeException("Negotiation not found"));
        n.setStatus("ACCEPTED");
        n.setPrixFinal(acceptedPrice);
        negociationRepository.save(n);
        
        messageRepository.save(new MessageNegociation(
            n.getId(), 
            "SYSTEM", 
            "🎉 Le vendeur a accepté l'offre de " + acceptedPrice + " MAD.", 
            acceptedPrice
        ));
        
        notifyUser(n.getAcheteurId(), "NEGO_ACCEPTED", "Félicitations ! Votre offre de " + acceptedPrice + " MAD a été acceptée.", n.getId());
        notifyUser(n.getVendeurId(), "NEGO_ACCEPTED", "Vous avez accepté l'offre de " + acceptedPrice + " MAD.", n.getId());
        
        return n;
    }

    public MessageNegociation saveMessage(MessageNegociation message) {
        final Negociation[] negoArr = new Negociation[1];
        negociationRepository.findById(message.getNegociationId()).ifPresent(n -> {
            if ("ACHETEUR".equals(message.getSender())) {
                n.setRounds(n.getRounds() + 1);
            }
            if (message.getPrice() > 0) {
                n.setPrixFinal(message.getPrice());
            }
            negoArr[0] = negociationRepository.save(n);
        });
        MessageNegociation saved = messageRepository.save(message);
        messagingTemplate.convertAndSend("/topic/negotiation/" + saved.getNegociationId(), saved);
        
        Negociation n = negoArr[0];
        if (n == null) {
            n = negociationRepository.findById(message.getNegociationId()).orElse(null);
        }
        if (n != null) {
            String sender = message.getSender();
            String content = message.getContent();
            if ("ACHETEUR".equals(sender) || "AGENT_ACHETEUR".equals(sender)) {
                notifyUser(n.getVendeurId(), "NEW_MESSAGE", "Nouveau message de l'acheteur : " + content, n.getId());
            } else if ("VENDEUR".equals(sender) || "AGENT_VENDEUR".equals(sender)) {
                notifyUser(n.getAcheteurId(), "NEW_MESSAGE", "Nouveau message du vendeur : " + content, n.getId());
            } else if ("SYSTEM".equals(sender)) {
                notifyUser(n.getAcheteurId(), "NEW_MESSAGE", "Notification système : " + content, n.getId());
                notifyUser(n.getVendeurId(), "NEW_MESSAGE", "Notification système : " + content, n.getId());
            }
        }
        return saved;
    }

    public MessageNegociation markAsSeen(UUID messageId) {
        MessageNegociation m = messageRepository.findById(messageId)
                .orElseThrow(() -> new RuntimeException("Message not found"));
        m.setSeen(true);
        m.setSeenAt(LocalDateTime.now());
        MessageNegociation saved = messageRepository.save(m);
        messagingTemplate.convertAndSend("/topic/negotiation/" + saved.getNegociationId() + "/seen", saved);
        return saved;
    }

    public Negociation updateMode(UUID id, String mode) {
        Negociation n = negociationRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Negotiation not found"));
        n.setMode(mode);
        return negociationRepository.save(n);
    }
    public Negociation closeNegociation(UUID id) {
        Negociation n = negociationRepository.findById(id)
                .orElseThrow(() -> new RuntimeException("Negotiation not found"));
        n.setStatus("CLOSED");
        negociationRepository.save(n);

        MessageNegociation closingMsg = new MessageNegociation(
            n.getId(), 
            "SYSTEM", 
            "❌ La négociation a été fermée après 3 budgets invalides.", 
            n.getPrixFinal() != null ? n.getPrixFinal() : 0.0
        );
        messageRepository.save(closingMsg);

        messagingTemplate.convertAndSend("/topic/negotiation/" + n.getId(), closingMsg);
        
        notifyUser(n.getAcheteurId(), "NEGO_CLOSED", "Négociation fermée après budgets invalides.", n.getId());
        notifyUser(n.getVendeurId(), "NEGO_CLOSED", "Négociation fermée pour le produit.", n.getId());

        return n;
    }

    public void deleteNegociation(java.util.UUID id) {
        messageRepository.deleteByNegociationId(id);
        negociationRepository.deleteById(id);
    }
}
