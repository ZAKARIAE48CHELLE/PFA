// Client-Side Controller — AuraMarket ETL Dashboard

const API_BASE = "http://localhost:5005";

// DOM Elements
const form = document.getElementById("etl-trigger-form");
const sourceSelect = document.getElementById("scraper-source");
const urlInput = document.getElementById("target-url");
const limitInput = document.getElementById("scrape-limit");
const btnTrigger = document.getElementById("btn-trigger");
const btnClearLogs = document.getElementById("btn-clear-logs");
const logConsole = document.getElementById("log-console");

// Preconfigured URLs for Scrapers
const preconfiguredUrls = {
    amazon: "https://www.amazon.fr/-/en/gp/new-releases/?ref_=nav_cs_newreleases",
    jumia: "https://www.jumia.ma/phones-tablets--smartphones/",
    avito: "https://www.avito.ma/fr/maroc/ordinateurs_portables-à_vendre",
    electroplanet: "https://www.electroplanet.ma/electromenager.html",
    steam: "https://store.steampowered.com/search/?specials=1"
};

// Handle scraper selection change to autofill URL
sourceSelect.addEventListener("change", (e) => {
    const selected = e.target.value;
    if (preconfiguredUrls[selected]) {
        urlInput.value = preconfiguredUrls[selected];
        writeLog(`[SYSTEM] Sélection : ${selected.toUpperCase()}. URL automatiquement configurée.`, "system");
    }
});

// Stats Elements
const statStatus = document.getElementById("stat-status");
const statProgress = document.getElementById("stat-progress");
const statSource = document.getElementById("stat-source");
const statCount = document.getElementById("stat-count");

// Pipeline Step Cards
const steps = {
    scraping: document.getElementById("step-scraping"),
    raw: document.getElementById("step-raw"),
    cleaning: document.getElementById("step-cleaning"),
    processed: document.getElementById("step-processed"),
    activeUpload: document.getElementById("step-active-upload"),
    dbIngest: document.getElementById("step-db-ingest")
};

let pollingInterval = null;
let eventSource = null;

// Write logs helper
function writeLog(line, type = "info") {
    const lineEl = document.createElement("div");
    lineEl.className = `log-line ${type}-line`;
    lineEl.textContent = line;
    logConsole.appendChild(lineEl);
    logConsole.scrollTop = logConsole.scrollHeight;
}

// Clear log console
btnClearLogs.addEventListener("click", () => {
    logConsole.innerHTML = '<div class="log-line system-line">[SYSTEM] Console effacée. Prêt.</div>';
});

// Update visual step statuses
function updateStepCards(status) {
    // Reset all
    Object.values(steps).forEach(step => {
        step.setAttribute("data-status", "pending");
        step.querySelector(".step-badge").textContent = "En Attente";
    });

    const statusMap = {
        "SCRAPING": () => {
            steps.scraping.setAttribute("data-status", "active");
            steps.scraping.querySelector(".step-badge").textContent = "Actif";
        },
        "RAW_ARCHIVING": () => {
            steps.scraping.setAttribute("data-status", "success");
            steps.scraping.querySelector(".step-badge").textContent = "Succès";
            steps.raw.setAttribute("data-status", "active");
            steps.raw.querySelector(".step-badge").textContent = "Actif";
        },
        "CLEANING": () => {
            steps.scraping.setAttribute("data-status", "success");
            steps.raw.setAttribute("data-status", "success");
            steps.cleaning.setAttribute("data-status", "active");
            steps.cleaning.querySelector(".step-badge").textContent = "Actif";
            
            steps.scraping.querySelector(".step-badge").textContent = "Succès";
            steps.raw.querySelector(".step-badge").textContent = "Succès";
        },
        "PROCESSED_ARCHIVING": () => {
            steps.scraping.setAttribute("data-status", "success");
            steps.raw.setAttribute("data-status", "success");
            steps.cleaning.setAttribute("data-status", "success");
            steps.processed.setAttribute("data-status", "active");
            steps.processed.querySelector(".step-badge").textContent = "Actif";
            
            steps.scraping.querySelector(".step-badge").textContent = "Succès";
            steps.raw.querySelector(".step-badge").textContent = "Succès";
            steps.cleaning.querySelector(".step-badge").textContent = "Succès";
        },
        "MINIO_UPLOAD": () => {
            steps.scraping.setAttribute("data-status", "success");
            steps.raw.setAttribute("data-status", "success");
            steps.cleaning.setAttribute("data-status", "success");
            steps.processed.setAttribute("data-status", "success");
            steps.activeUpload.setAttribute("data-status", "active");
            steps.activeUpload.querySelector(".step-badge").textContent = "Actif";
            
            steps.scraping.querySelector(".step-badge").textContent = "Succès";
            steps.raw.querySelector(".step-badge").textContent = "Succès";
            steps.cleaning.querySelector(".step-badge").textContent = "Succès";
            steps.processed.querySelector(".step-badge").textContent = "Succès";
        },
        "DATABASE_INGESTION": () => {
            steps.scraping.setAttribute("data-status", "success");
            steps.raw.setAttribute("data-status", "success");
            steps.cleaning.setAttribute("data-status", "success");
            steps.processed.setAttribute("data-status", "success");
            steps.activeUpload.setAttribute("data-status", "success");
            steps.dbIngest.setAttribute("data-status", "active");
            steps.dbIngest.querySelector(".step-badge").textContent = "Actif";
            
            steps.scraping.querySelector(".step-badge").textContent = "Succès";
            steps.raw.querySelector(".step-badge").textContent = "Succès";
            steps.cleaning.querySelector(".step-badge").textContent = "Succès";
            steps.processed.querySelector(".step-badge").textContent = "Succès";
            steps.activeUpload.querySelector(".step-badge").textContent = "Succès";
        },
        "COMPLETE": () => {
            Object.values(steps).forEach(step => {
                step.setAttribute("data-status", "success");
                step.querySelector(".step-badge").textContent = "Succès";
            });
        },
        "FAILED": () => {
            // Find current active step and set it to failed
            // For simplicity, if we failed, we inspect the status of elements
            // Let's set step active or failed based on status
        }
    };

    if (statusMap[status]) {
        statusMap[status]();
    }
}

// Start polling for pipeline status updates
function startStatusPolling() {
    if (pollingInterval) clearInterval(pollingInterval);
    
    pollingInterval = setInterval(async () => {
        try {
            const resp = await fetch(`${API_BASE}/api/etl/status`);
            const state = await resp.json();
            
            // Update stats indicators
            statStatus.textContent = state.status;
            statProgress.textContent = `${state.progress}%`;
            statSource.textContent = state.source || "Détection...";
            statCount.textContent = state.scraped_count || 0;
            
            // Map colors to stats
            if (state.status === "COMPLETE") {
                statStatus.className = "stat-value text-green";
                writeLog("[SYSTEM] Processus complété avec succès !", "success");
                stopPipelineIngestion();
            } else if (state.status === "FAILED") {
                statStatus.className = "stat-value text-red";
                writeLog(`[SYSTEM] Échec du pipeline: ${state.error_message}`, "error");
                
                // Set whatever steps were not success to pending or failed
                Object.entries(steps).forEach(([key, card]) => {
                    const status = card.getAttribute("data-status");
                    if (status === "active") {
                        card.setAttribute("data-status", "failed");
                        card.querySelector(".step-badge").textContent = "Échec";
                    }
                });
                stopPipelineIngestion();
            } else {
                statStatus.className = "stat-value text-purple";
            }
            
            if (state.status !== "FAILED") {
                updateStepCards(state.status);
            }
            
        } catch (e) {
            console.error("Status polling failed:", e);
        }
    }, 2000);
}

// Subscribe to real-time Server-Sent Events log stream
function subscribeToSSELogs() {
    if (eventSource) eventSource.close();
    
    eventSource = new EventSource(`${API_BASE}/api/etl/logs/stream`);
    
    eventSource.onmessage = (event) => {
        const line = event.data;
        if (line === "keepalive") return;
        
        let type = "info";
        if (line.includes("❌") || line.includes("ERROR") || line.includes("failed") || line.includes("Failed")) {
            type = "error";
        } else if (line.includes("🎉") || line.includes("COMPLETE") || line.includes("completed") || line.includes("success")) {
            type = "success";
        } else if (line.includes("🚀") || line.includes("[SYSTEM]") || line.includes("STARTING")) {
            type = "system";
        } else if (line.includes("⚠️") || line.includes("WARNING")) {
            type = "warning";
        }
        
        writeLog(line, type);
    };
    
    eventSource.onerror = (e) => {
        console.warn("SSE connection error. Reconnecting...", e);
    };
}

// Clean up execution polling
function stopPipelineIngestion() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
    if (eventSource) {
        // Leave it running for a second to fetch trailing logs, then close
        setTimeout(() => {
            if (eventSource) {
                eventSource.close();
                eventSource = null;
            }
        }, 3000);
    }
    btnTrigger.disabled = false;
    btnTrigger.innerHTML = '<i class="fa-solid fa-rocket btn-icon"></i> Lancer le Pipeline ETL';
}

// Trigger Form Submission
form.addEventListener("submit", async (e) => {
    e.preventDefault();
    
    const url = urlInput.value.trim();
    const limit = limitInput.value;
    const mode = document.querySelector('input[name="ingest-mode"]:checked').value;
    
    if (!url) return;
    
    btnTrigger.disabled = true;
    btnTrigger.innerHTML = '<i class="fa-solid fa-circle-notch animate-spin btn-icon"></i> Pipeline en cours...';
    
    // Clear display
    statStatus.textContent = "SCRAPING";
    statProgress.textContent = "0%";
    statSource.textContent = "Détection...";
    statCount.textContent = "0";
    
    writeLog(`[SYSTEM] Lancement du pipeline sur l'URL: ${url}`, "system");
    
    try {
        const resp = await fetch(`${API_BASE}/api/etl/trigger`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url, limit, mode })
        });
        
        const data = await resp.json();
        
        if (resp.status !== 200) {
            throw new Error(data.error || "Failed to trigger pipeline");
        }
        
        // Start streaming logs & polling statuses
        subscribeToSSELogs();
        startStatusPolling();
        
    } catch (err) {
        writeLog(`[SYSTEM] Erreur de déclenchement: ${err.message}`, "error");
        stopPipelineIngestion();
    }
});
