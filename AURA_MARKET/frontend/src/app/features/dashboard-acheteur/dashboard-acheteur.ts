import { Component, OnInit, OnDestroy, inject, ViewChild, ElementRef, AfterViewChecked } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ProductService, Produit, Offre } from '../../core/services/product.service';
import { NegotiationService, Negociation, MessageNegociation } from '../../core/services/negotiation.service';
import { CartService } from '../../core/services/cart.service';
import { Router, RouterModule } from '@angular/router';
import { forkJoin, Subscription } from 'rxjs';
import { AuthService } from '../../core/services/auth.service';

@Component({
  selector: 'app-dashboard-acheteur',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterModule],
  templateUrl: './dashboard-acheteur.html',
  styleUrl: './dashboard-acheteur.css'
})
export class DashboardAcheteurComponent implements OnInit, OnDestroy, AfterViewChecked {
  @ViewChild('scrollMe') private myScrollContainer?: ElementRef;
  
  negociations: Negociation[] = [];
  produits: Produit[] = [];
  selectedNego?: Negociation;
  isSending = false;
  statusMessage = '';
  statusType: 'success' | 'danger' = 'success';
  
  // Buyer Agent states
  autoNegoInProgress = false;
  autoNegoTarget: number = 0;
  aiSuggestion: string | undefined;
  sessionId = 'session_' + Math.random().toString(36).substring(7);
  negociationTerminee = false;
  prixFinal: number | undefined;
  
  private messageSubscription?: Subscription;
  private seenSubscription?: Subscription;
  private notificationSubscription?: Subscription;
  private currentUserId = '';

  private negoService = inject(NegotiationService);
  private productService = inject(ProductService);
  private cartService = inject(CartService);
  private router = inject(Router);
  private authService = inject(AuthService);
  messages: MessageNegociation[] = [];
  newMessagePrice: number | undefined;
  newMessageText: string = '';
  activeTab: 'MANUAL' | 'AUTO' = 'MANUAL';
  
  selectedStatusFilter: 'ALL' | 'OPEN' | 'ACCEPTED' | 'CLOSED' = 'ALL';

  get filteredNegociations(): Negociation[] {
    if (this.selectedStatusFilter === 'ALL') {
      return this.negociations;
    }
    return this.negociations.filter(n => n.status === this.selectedStatusFilter);
  }

  setStatusFilter(filter: 'ALL' | 'OPEN' | 'ACCEPTED' | 'CLOSED') {
    this.selectedStatusFilter = filter;
    const filtered = this.filteredNegociations;
    if (filtered.length > 0) {
      if (!this.selectedNego || !filtered.some(x => x.id === this.selectedNego!.id)) {
        this.selectNego(filtered[0]);
      }
    } else {
      this.selectedNego = undefined;
    }
  }

  ngOnInit() {
    this.currentUserId = this.authService.currentUserValue?.id || '';
    this.loadData();
    this.setupNotificationSubscription();
  }

  ngOnDestroy() {
    if (this.messageSubscription) this.messageSubscription.unsubscribe();
    if (this.seenSubscription) this.seenSubscription.unsubscribe();
    if (this.notificationSubscription) this.notificationSubscription.unsubscribe();
  }

  setupNotificationSubscription() {
    if (this.notificationSubscription) this.notificationSubscription.unsubscribe();
    if (!this.currentUserId) return;
    this.notificationSubscription = this.negoService.subscribeToUserNotifications(this.currentUserId).subscribe(notif => {
      console.log('[DashboardAcheteur] Received notification:', notif);
      
      const isActiveChatMsg = notif.type === 'NEW_MESSAGE' && this.selectedNego && this.selectedNego.id === notif.negociationId;
      
      if (!isActiveChatMsg) {
        this.showStatus(notif.message, 'success');
        this.loadData();
      }
    });
  }

  showStatus(msg: string, type: 'success' | 'danger' = 'success') {
    this.statusMessage = msg;
    this.statusType = type;
    setTimeout(() => this.statusMessage = '', 5000);
  }

  ngAfterViewChecked() {
    this.scrollToBottom();
  }

  scrollToBottom(): void {
    try {
      if (this.myScrollContainer) {
        this.myScrollContainer.nativeElement.scrollTop = this.myScrollContainer.nativeElement.scrollHeight;
      }
    } catch (err) { }
  }

  private fetchedIds = new Set<string>();

  loadData() {
    forkJoin({
      n: this.negoService.getNegociations(),
      p: this.productService.getProduits()
    }).subscribe({
      next: ({ n, p }) => {
        this.negociations = n.sort((a, b) => new Date(b.date || 0).getTime() - new Date(a.date || 0).getTime());
        this.produits = p;

        if (this.selectedNego) {
          const updated = n.find(x => x.id === this.selectedNego!.id);
          if (updated) {
            this.selectedNego = updated;
            if (updated.mode) {
              this.activeTab = updated.mode as 'MANUAL' | 'AUTO';
            }
          }
        } else {
          const filtered = this.filteredNegociations;
          if (filtered.length > 0) {
            this.selectNego(filtered[0]);
          }
        }
        this.fetchMissingProducts();
      },
      error: (err) => {
        console.error('[DashboardAcheteur] Erreur lors du chargement des données:', err);
      }
    });
  }

  private fetchMissingProducts() {
    if (!this.negociations.length) return;
    
    const currentProductIds = new Set(this.produits.map(p => p.id));
    
    this.negociations.forEach(nego => {
      const pid = nego.produitId;
      if (pid && !currentProductIds.has(pid) && !this.fetchedIds.has(pid)) {
        this.fetchedIds.add(pid);
        this.productService.getProduitById(pid).subscribe({
          next: (p) => {
            if (p && !this.produits.some(x => x.id === p.id)) {
              this.produits = [...this.produits, p];
            }
          },
          error: () => {
            console.warn(`[DashboardAcheteur] Impossible de charger le produit ${pid}`);
          }
        });
      }
    });
  }

  selectNego(nego: Negociation) {
    this.selectedNego = nego;
    this.negociationTerminee = false;
    this.loadMessages(nego.id);
    this.setupWebSocket(nego.id);
    if (nego.mode) {
      this.activeTab = nego.mode as 'MANUAL' | 'AUTO';
    }
  }

  chooseMode(mode: 'MANUAL' | 'AUTO') {
    if (!this.selectedNego || this.isSending) return;
    this.isSending = true;
    this.negoService.updateMode(this.selectedNego.id, mode).subscribe({
      next: (updatedNego) => {
        this.selectedNego!.mode = mode;
        this.activeTab = mode;
        this.isSending = false;
        this.showStatus(`Mode de négociation ${mode === 'MANUAL' ? 'manuel' : 'automatique'} sélectionné.`);
        this.loadData();
      },
      error: (err) => {
        console.error('Error selecting mode:', err);
        this.showStatus("Impossible de choisir le mode de négociation.", 'danger');
        this.isSending = false;
      }
    });
  }

  private setupWebSocket(negoId: string) {
    if (this.messageSubscription) this.messageSubscription.unsubscribe();
    if (this.seenSubscription) this.seenSubscription.unsubscribe();

    this.messageSubscription = this.negoService.subscribeToNegotiation(negoId).subscribe(msg => {
      if (!this.messages.some(m => m.id === msg.id)) {
        this.messages.push(msg);
        this.scrollToBottom();
        // If message is from others and not seen, mark as seen
        if (msg.sender !== 'ACHETEUR' && !msg.seen) {
          this.markMessageAsSeen(msg);
        }
        if (msg.sender !== 'ACHETEUR') {
          this.showStatus(`Nouveau message de ${msg.sender === 'VENDEUR' ? 'Vendeur' : 'Système'}`);
        }
        if (msg.sender === 'SYSTEM') {
          this.loadData();
        }
      }
    });

    this.seenSubscription = this.negoService.subscribeToSeenEvents(negoId).subscribe(msg => {
      const existing = this.messages.find(m => m.id === msg.id);
      if (existing) {
        existing.seen = true;
        existing.seenAt = msg.seenAt;
      }
    });
  }

  private markMessageAsSeen(msg: MessageNegociation) {
    if (msg.id) {
      this.negoService.markAsSeen(msg.id).subscribe();
    }
  }

  loadMessages(negoId: string) {
    this.negoService.getMessages(negoId).subscribe(m => {
      this.messages = m;
      // Mark unread messages as seen
      m.filter(msg => msg.sender !== 'ACHETEUR' && !msg.seen).forEach(msg => this.markMessageAsSeen(msg));
    });
  }

  handleAutoResult(result: any, prixActuel: number) {
    if (result.status === 'INVALID_BUDGET') {
      const contentStr = result.message || result.reponse || `Votre budget de ${this.autoNegoTarget} MAD est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir.`;
      const msg: MessageNegociation = {
        negociationId: this.selectedNego!.id,
        sender: 'SYSTEM',
        content: contentStr,
        price: prixActuel,
        timestamp: new Date().toISOString()
      };
      const existingInvalidCount = this.messages.filter(m => m.sender === 'SYSTEM' && m.content.includes('est inférieur au prix minimum')).length;
      this.messages.push(msg);
      this.negoService.saveMessage(msg).subscribe({
        next: () => {
          if (existingInvalidCount + 1 >= 3) {
            this.negoService.closeNegociation(this.selectedNego!.id).subscribe({
              next: () => this.loadData()
            });
          }
        }
      });
      return;
    }

    if (!result.trace) return;

    // Injecter chaque round comme messages alternés
    result.trace.forEach((round: any, index: number) => {
      // Message acheteur (IA)
      setTimeout(() => {
        const msg: MessageNegociation = {
          negociationId: this.selectedNego!.id,
          sender: 'AGENT_ACHETEUR',
          content: round.buyerMessage,
          price: round.buyerOffer,
          round: round.round,
          timestamp: new Date().toISOString()
        };
        this.messages.push(msg);
      }, index * 800);

      // Message vendeur
      setTimeout(() => {
        const msg: MessageNegociation = {
          negociationId: this.selectedNego!.id,
          sender: 'AGENT_VENDEUR',
          content: round.sellerMessage,
          price: round.sellerResponse,
          round: round.round,
          timestamp: new Date().toISOString()
        };
        this.messages.push(msg);
      }, index * 800 + 400);
    });

    // Message final après tous les rounds
    setTimeout(() => {
      const msg: MessageNegociation = {
        negociationId: this.selectedNego!.id,
        sender: 'SYSTEM',
        content: result.accordTrouve ? '🎉 ' + result.message : '❌ ' + result.message,
        price: result.prixFinal || prixActuel,
        isFinal: true,
        timestamp: new Date().toISOString()
      };
      this.messages.push(msg);
      this.negoService.saveMessage(msg).subscribe(() => {
        this.loadData();
      });
      this.scrollToBottom();
    }, result.trace.length * 800 + 400);
  }

  getProduitForNego(produitId: string | undefined): Produit | undefined {
    if (!produitId) return undefined;
    return this.produits.find(p => p.id === produitId);
  }

  sendMessage() {
    if (!this.selectedNego || this.isSending) return;
    if (!this.newMessageText.trim() && !this.newMessagePrice) return;
    
    const price = this.newMessagePrice || 0;
    const text = this.newMessageText.trim();
    
    this.newMessagePrice = undefined;
    this.newMessageText = '';
    this.isSending = true;

    const content = text ? text : `Je propose un prix de ${price} MAD`;

    const userMsg: MessageNegociation = {
      negociationId: this.selectedNego.id,
      sender: 'ACHETEUR',
      content: content,
      price: price
    };

    this.negoService.saveMessage(userMsg).subscribe({
      next: (savedMsg) => {
        if (this.selectedNego) {
          this.selectedNego.rounds = (this.selectedNego.rounds || 0) + 1;
          if (savedMsg.price > 0) {
            this.selectedNego.prixFinal = savedMsg.price;
          }
        }
        if (!this.messages.some(m => m.id === savedMsg.id)) {
          this.messages.push(savedMsg);
          this.scrollToBottom();
        }
        this.isSending = false;
      },
      error: (err) => {
        console.error('Save message error:', err);
        this.showStatus("Impossible d'envoyer le message.", 'danger');
        this.isSending = false;
      }
    });
  }

  get currentPrixPlancher(): number {
    if (!this.selectedNego) return 0;
    const produit = this.getProduitForNego(this.selectedNego.produitId);
    return produit?.prixPlancher || this.selectedNego.prixInitial * 0.6;
  }

  get hasAutoNegoRun(): boolean {
    return this.messages.some(m => 
      m.sender === 'AGENT_ACHETEUR' || m.sender === 'AGENT_VENDEUR' ||
      (m.sender === 'SYSTEM' && m.isFinal && !m.content.includes('insuffisant') && !m.content.includes('inférieur') && !m.content.includes('erreur') && !m.content.includes('invalide')) ||
      (m.sender === 'SYSTEM' && m.content.includes('déjà terminée'))
    );
  }

  get isBudgetInvalid(): boolean {
    return this.newMessagePrice !== undefined && this.newMessagePrice !== null && this.newMessagePrice <= 0;
  }

  get isBudgetValid(): boolean {
    return this.newMessagePrice !== undefined && this.newMessagePrice !== null && this.newMessagePrice >= this.currentPrixPlancher;
  }

  get budgetMargin(): string | null {
    if (this.newMessagePrice === undefined || this.newMessagePrice === null || !this.selectedNego || this.newMessagePrice < this.currentPrixPlancher) return null;
    const currentPrice = this.selectedNego.prixFinal || this.selectedNego.prixInitial;
    if (this.newMessagePrice < currentPrice) {
      // Return a descriptive string or a ratio instead of a raw margin against the secret min if preferred, 
      // but here we just hide the "minimum" from being subtracted.
      // We can just return 'Valide' or the distance to current price.
      return `✓ Votre budget est dans une zone négociable.`;
    }
    return null;
  }

  startAutoNego() {
    if (!this.selectedNego || !this.newMessagePrice || this.isSending || this.autoNegoInProgress) return;
    
    const target = this.newMessagePrice;
    const prixPlancher = this.currentPrixPlancher;
    const prixActuel = this.selectedNego.prixFinal || this.selectedNego.prixInitial;

    if (prixPlancher > 0 && target < prixPlancher) {
      const invalidMsg = `Votre budget de ${target} MAD est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir.`;
      this.showStatus(invalidMsg, 'danger');
      const errorMsg: MessageNegociation = {
        negociationId: this.selectedNego.id,
        sender: 'SYSTEM',
        content: invalidMsg,
        price: prixActuel,
        timestamp: new Date().toISOString()
      };
      const existingInvalidCount = this.messages.filter(m => m.sender === 'SYSTEM' && m.content.includes('est inférieur au prix minimum')).length;
      this.messages.push(errorMsg);
      this.negoService.saveMessage(errorMsg).subscribe({
        next: () => {
          if (existingInvalidCount + 1 >= 3) {
            this.negoService.closeNegociation(this.selectedNego!.id).subscribe({
              next: () => this.loadData()
            });
          }
        }
      });
      this.newMessagePrice = undefined;
      return;
    }

    this.newMessagePrice = undefined;
    this.isSending = true;
    this.autoNegoInProgress = true;
    this.autoNegoTarget = target;

    const userMsg: MessageNegociation = {
      negociationId: this.selectedNego.id,
      sender: 'SYSTEM',
      content: `🤖 L'acheteur a lancé une négociation automatique avec un budget de ${target} MAD.`,
      price: 0
    };

    this.negoService.saveMessage(userMsg).subscribe(() => {
      this.loadMessages(this.selectedNego!.id);
      
      this.negoService.startAcheteurNegoAuto(this.selectedNego!, target, prixPlancher, this.sessionId).subscribe({
        next: (res) => {
          this.autoNegoInProgress = false;
          this.isSending = false;
          this.handleAutoResult(res, prixActuel);
          
          if (res.status === 'ACCEPTED') {
            this.negociationTerminee = true;
            this.prixFinal = res.prixFinal || res.budget;
            this.selectedNego!.prixFinal = this.prixFinal || 0;
            this.negoService.acceptNegociation(this.selectedNego!.id, this.prixFinal || 0).subscribe({
              next: () => this.loadData(),
              error: () => this.loadData()
            });
          } else {
            if (res.status === 'NO_AGREEMENT') {
              this.selectedNego!.prixFinal = res.prixFinal;
            }
          }
        },
        error: (err) => {
          this.autoNegoInProgress = false;
          this.showStatus("L'assistant n'a pas pu démarrer la négociation automatique.", 'danger');
          this.isSending = false;
        }
      });
    });
  }

  askAISuggestion() {
    if (!this.selectedNego || this.isSending) return;
    
    this.isSending = true;
    const lastMsg = this.messages.length > 0 ? this.messages[this.messages.length-1].content : "Début de négo";

    this.negoService.sendAcheteurNegoMessage(lastMsg, this.selectedNego.id, this.sessionId).subscribe({
      next: (res) => {
        this.aiSuggestion = res.reponse;
        this.isSending = false;
      },
      error: () => {
        this.showStatus("Impossible de contacter l'assistant IA.", 'danger');
        this.isSending = false;
      }
    });
  }

  useAISuggestion() {
    if (!this.aiSuggestion) return;
    
    // Attempt to extract a price like "1200 MAD" or "1200.50 MAD" or just "1200"
    const match = this.aiSuggestion.match(/(\d+(?:[.,]\d+)?)/);
    if (match) {
      this.newMessagePrice = parseFloat(match[1].replace(',', '.'));
      this.showStatus("Prix suggéré appliqué !");
    }
    this.aiSuggestion = undefined;
  }

  deleteNego(event: Event, id: string) {
    event.stopPropagation();
    this.negoService.deleteNegociation(id).subscribe(() => {
      this.showStatus('Négociation supprimée');
      this.loadData();
      if (this.selectedNego?.id === id) {
        this.selectedNego = undefined;
        this.messages = [];
      }
    });
  }

  accepterOffre() {
    if (!this.selectedNego || this.isSending) return;
    
    const p = this.getProduitForNego(this.selectedNego.produitId);
    if (!p) return;

    this.isSending = true;
    this.showStatus("Acceptation en cours...");

    const negotiatedProduct = { 
      ...p, 
      prixNegocie: this.selectedNego.prixFinal 
    };

    this.cartService.addToCart(negotiatedProduct);
    
    this.isSending = false;
    this.router.navigate(['/checkout']);
  }

  selectOfferFromHistory(price: number) {
    if (this.selectedNego) {
      this.selectedNego.prixFinal = price;
    }
  }

  getUnreadCountForNego(negoId: string): number {
    // This would ideally be part of the Negociation object from backend
    // For now, if we don't have all messages, this is a placeholder
    return 0; 
  }

  getGlobalUnreadCount(): number {
    return 0;
  }
}
