import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, Subject } from 'rxjs';
import { API_CONFIG } from '../config/api.config';
import * as Stomp from 'stompjs';
import SockJS from 'sockjs-client';
import { AuthService } from './auth.service';
import { Produit } from './product.service';

export interface Negociation {
  id: string;
  rounds: number;
  prixInitial: number;
  prixFinal: number;
  acheteurId: string;
  vendeurId?: string;
  produitId: string;
  offreId?: string;
  status?: string;
  date?: string;
  mode?: string;
}

export interface MessageNegociation {
  id?: string;
  negociationId: string;
  sender: 'ACHETEUR' | 'VENDEUR' | 'AGENT_ACHETEUR' | 'AGENT_VENDEUR' | 'SYSTEM';
  content: string;
  price: number;
  timestamp?: string;
  seen?: boolean;
  seenAt?: string;
  round?: number;
  isFinal?: boolean;
}

@Injectable({
  providedIn: 'root'
})
export class NegotiationService {
  private apiUrl = `${API_CONFIG.baseUrl}/negotiations`;
  private stompClient: any;
  private messageSubject = new Subject<MessageNegociation>();
  private seenSubject = new Subject<MessageNegociation>();

  constructor(private http: HttpClient, private authService: AuthService) {
    this.initWebSocket();
  }

  private initWebSocket() {
    const socket = new SockJS(`${API_CONFIG.baseUrl}/ws-negotiation`);
    this.stompClient = Stomp.over(socket);
    this.stompClient.debug = () => {}; // Disable logs
    this.stompClient.connect({}, () => {
      console.log('WebSocket connected');
    });
  }

  subscribeToNegotiation(negoId: string): Observable<MessageNegociation> {
    const topic = `/topic/negotiation/${negoId}`;
    this.stompClient.subscribe(topic, (sdkEvent: any) => {
      const msg = JSON.parse(sdkEvent.body);
      this.messageSubject.next(msg);
    });
    return this.messageSubject.asObservable();
  }

  subscribeToSeenEvents(negoId: string): Observable<MessageNegociation> {
    const topic = `/topic/negotiation/${negoId}/seen`;
    this.stompClient.subscribe(topic, (sdkEvent: any) => {
      const msg = JSON.parse(sdkEvent.body);
      this.seenSubject.next(msg);
    });
    return this.seenSubject.asObservable();
  }

  private getHeaders(): HttpHeaders {
    return new HttpHeaders({
      'Authorization': `Bearer ${this.authService.getToken()}`,
      'ngrok-skip-browser-warning': 'true'
    });
  }

  getNegociations(): Observable<Negociation[]> {
    return this.http.get<Negociation[]>(this.apiUrl, { headers: this.getHeaders() });
  }

  getMessages(negoId: string): Observable<MessageNegociation[]> {
    return this.http.get<MessageNegociation[]>(`${this.apiUrl}/${negoId}/messages`, { headers: this.getHeaders() });
  }

  getSellerNegociations(vendeurId: string): Observable<Negociation[]> {
    return this.http.get<Negociation[]>(`${this.apiUrl}/seller/${vendeurId}`, { headers: this.getHeaders() });
  }

  acceptNegociation(negoId: string, acceptedPrice: number): Observable<Negociation> {
    return this.http.post<Negociation>(`${this.apiUrl}/${negoId}/accept`, { acceptedPrice }, { headers: this.getHeaders() });
  }

  updateMode(negoId: string, mode: string): Observable<Negociation> {
    return this.http.patch<Negociation>(`${this.apiUrl}/${negoId}/mode`, { mode }, { headers: this.getHeaders() });
  }

  closeNegociation(negoId: string): Observable<Negociation> {
    return this.http.post<Negociation>(`${this.apiUrl}/${negoId}/close`, {}, { headers: this.getHeaders() });
  }

  createNegociation(negociation: any): Observable<Negociation> {
    return this.http.post<Negociation>(this.apiUrl, negociation, { headers: this.getHeaders() });
  }

  saveMessage(message: MessageNegociation): Observable<MessageNegociation> {
    return this.http.post<MessageNegociation>(`${this.apiUrl}/messages`, message, { headers: this.getHeaders() });
  }

  markAsSeen(messageId: string): Observable<MessageNegociation> {
    return this.http.patch<MessageNegociation>(`${this.apiUrl}/messages/${messageId}/seen`, {}, { headers: this.getHeaders() });
  }

  ajusterNegociation(nego: Negociation, prixPropose: number, history: number[], prixPlancher: number, produit: Produit): Observable<any> {
    const prixNegociationBase =
      produit.prixOffre && produit.prixOffre > 0 && produit.prixOffre < produit.prix
        ? produit.prixOffre
        : produit.prix;

    const payload = {
      negociationId: nego.id,
      produitId: nego.produitId,
      prixInitial: prixNegociationBase,
      prixActuel: nego.prixFinal || prixNegociationBase,
      prixMin: prixPlancher,
      prixPropose: prixPropose,
      roundActuel: (nego.rounds || 0) + 1,
      roundsMax: 5,
      historiqueOffres: history
    };
    console.log('[NegotiationService] Payload manual nego:', JSON.stringify(payload));
    return this.http.post<any>(`${API_CONFIG.baseUrl}/agent/nego/manual`, payload, { headers: this.getHeaders() });
  }

  deleteNegociation(id: string): Observable<void> {
    return this.http.delete<void>(`${this.apiUrl}/${id}`, { headers: this.getHeaders() });
  }

  // --- AgentAcheteur methods ---

  askAcheteurChat(message: string, sessionId: string): Observable<any> {
    const payload = { message, sessionId };
    return this.http.post<any>(`${API_CONFIG.baseUrl}/agent/acheteur/chat`, payload, { headers: this.getHeaders() });
  }

  startAcheteurNegoAuto(nego: Negociation, prixCible: number, prixPlancher: number, sessionId: string): Observable<any> {
    const payload = {
      negociationId: nego.id,
      produitId: nego.produitId,
      prixActuel: nego.prixFinal || nego.prixInitial,
      prixInitial: nego.prixInitial,
      prixMin: prixPlancher,
      budget: prixCible,
      roundActuel: (nego.rounds || 0) + 1,
      roundsMax: 5,
      sessionId: sessionId
    };
    return this.http.post<any>(`${API_CONFIG.baseUrl}/agent/nego/auto/start`, payload, { headers: this.getHeaders() });
  }

  sendAcheteurNegoMessage(message: string, negoId: string, sessionId: string): Observable<any> {
    const payload = { message, negociationId: negoId, sessionId };
    return this.http.post<any>(`${API_CONFIG.baseUrl}/agent/acheteur/nego/message`, payload, { headers: this.getHeaders() });
  }

  commenterNegociation(payload: any): Observable<any> {
    return this.http.post<any>(`${API_CONFIG.baseUrl}/agent/acheteur/commenter`, payload, { headers: this.getHeaders() });
  }

  subscribeToUserNotifications(userId: string): Observable<any> {
    const topic = `/topic/user/${userId}/notifications`;
    const notificationSubject = new Subject<any>();
    
    const checkAndSubscribe = () => {
      if (this.stompClient && this.stompClient.connected) {
        this.stompClient.subscribe(topic, (sdkEvent: any) => {
          try {
            const notification = JSON.parse(sdkEvent.body);
            notificationSubject.next(notification);
          } catch (e) {
            console.error('Error parsing notification:', e);
          }
        });
      } else {
        setTimeout(checkAndSubscribe, 100);
      }
    };
    
    checkAndSubscribe();
    return notificationSubject.asObservable();
  }
}
