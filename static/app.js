// app.js - High-Performance Client Logic for Smart Mobility & Document Intelligence

// Global State
let ws = null;
let videoStream = null;
let streamInterval = null;
let isStreaming = false;
let cameraFacingMode = 'environment'; // 'environment' (back) or 'user' (front)
let isMuted = false;
let lastSpokenText = "";
let lastSpokenTime = 0;
let selectedOcrFile = null;
let selectedSceneFile = null;

// DOM Elements
const video = document.getElementById('camera-video');
const canvas = document.getElementById('camera-canvas');
const displayImg = document.getElementById('annotated-display');
const alertBadge = document.getElementById('alert-badge');
const alertGuidance = document.getElementById('alert-guidance');
const startBtn = document.getElementById('start-stream-btn');
const toggleCamBtn = document.getElementById('toggle-camera-btn');
const muteBtn = document.getElementById('mute-audio-btn');
const serverDot = document.getElementById('server-dot');
const serverText = document.getElementById('server-text');

// 1. Navigation Controller
function setupNavigation() {
    const desktopTabs = document.querySelectorAll('.nav-tab');
    const mobileTabs = document.querySelectorAll('.mobile-nav-item');
    const modules = document.querySelectorAll('.module-view');

    function switchTab(targetId) {
        // Sync desktop tabs
        desktopTabs.forEach(tab => {
            if (tab.getAttribute('data-target') === targetId) {
                tab.classList.add('active');
            } else {
                tab.classList.remove('active');
            }
        });

        // Sync mobile tabs
        mobileTabs.forEach(tab => {
            if (tab.getAttribute('data-target') === targetId) {
                tab.classList.add('active');
            } else {
                tab.classList.remove('active');
            }
        });

        // Toggle modules
        modules.forEach(mod => {
            if (mod.id === targetId) {
                mod.classList.add('active');
            } else {
                mod.classList.remove('active');
            }
        });

        // Stop stream if moving away from mobility
        if (targetId !== 'mobility-module' && isStreaming) {
            stopStreaming();
        }
    }

    desktopTabs.forEach(tab => {
        tab.addEventListener('click', () => switchTab(tab.getAttribute('data-target')));
    });

    mobileTabs.forEach(tab => {
        tab.addEventListener('click', () => switchTab(tab.getAttribute('data-target')));
    });
}

// 2. Text-to-Speech (TTS) Engine
function speak(text, force = false) {
    if (isMuted || !text) return;
    
    const currentTime = Date.now();
    const timeDelta = currentTime - lastSpokenTime;

    // Prevent spamming the same instruction within 4 seconds unless forced (e.g. Critical warning)
    if (text === lastSpokenText && timeDelta < 4000 && !force) {
        return;
    }

    // Cancel current speech if forced (urgency)
    if (force) {
        window.speechSynthesis.cancel();
    }

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = force ? 1.15 : 1.0; // Speak slightly faster for urgent messages
    utterance.pitch = force ? 1.25 : 1.0;
    
    utterance.onstart = () => {
        lastSpokenText = text;
        lastSpokenTime = Date.now();
    };

    window.speechSynthesis.speak(utterance);
}

// 3. Server HTTP Health Check (Runs periodically to monitor server state)
async function checkServerHealth() {
    const loc = window.location;
    const host = loc.host ? loc.host : 'localhost:8000';
    const protocol = loc.protocol === 'file:' ? 'http:' : loc.protocol;
    const url = `${protocol}//${host}/`;
    
    try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 2000); // 2s timeout
        
        const response = await fetch(url, { 
            method: 'GET', 
            cache: 'no-cache',
            signal: controller.signal
        });
        clearTimeout(timeoutId);
        
        if (response.ok || response.status === 200) {
            serverDot.className = 'status-dot connected';
            serverText.innerText = 'Connected';
            return true;
        }
    } catch (e) {
        serverDot.className = 'status-dot';
        serverText.innerText = 'Offline';
        return false;
    }
}

// 4. Smart Mobility WebSocket Streaming
function getWebSocketUrl() {
    const loc = window.location;
    const protocol = loc.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = loc.host ? loc.host : 'localhost:8000';
    return `${protocol}//${host}/mobility/stream`;
}

function initWebSocket() {
    return new Promise((resolve, reject) => {
        try {
            ws = new WebSocket(getWebSocketUrl());
            
            ws.onopen = () => {
                checkServerHealth();
                resolve(ws);
            };

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    
                    // Render annotated frame
                    if (data.annotated_frame) {
                        displayImg.src = data.annotated_frame;
                    }

                    // Update UI Alerts & TTS
                    const risk = data.risk_level || 'safe';
                    const guidance = data.navigation_guidance || 'Path clear';
                    
                    alertBadge.className = `alert-badge ${risk}`;
                    alertBadge.innerText = risk;
                    alertGuidance.innerText = guidance;
                    
                    // Viewfinder border highlight styling
                    const viewfinder = document.getElementById('viewfinder');
                    viewfinder.className = `viewfinder-wrapper ${risk}`;

                    // Speak instructions
                    if (risk === 'critical' || risk === 'danger' || risk === 'warning') {
                        speak(`Alert! ${guidance}`, true);
                    } else {
                        speak(guidance);
                    }

                } catch (e) {
                    console.error("Error parsing WebSocket message:", e);
                }
            };

            ws.onerror = (err) => {
                console.error("WebSocket Error:", err);
                checkServerHealth();
                reject(err);
            };

            ws.onclose = () => {
                checkServerHealth();
                if (isStreaming) {
                    stopStreaming();
                }
            };

        } catch (e) {
            reject(e);
        }
    });
}

async function startStreaming() {
    try {
        const loadingOverlay = document.getElementById('mobility-loader');
        loadingOverlay.classList.add('active');

        // Initialize connection
        await initWebSocket();

        // Get camera media
        const constraints = {
            video: {
                facingMode: cameraFacingMode,
                width: { ideal: 640 },
                height: { ideal: 480 },
                frameRate: { ideal: 15 }
            },
            audio: false
        };

        videoStream = await navigator.mediaDevices.getUserMedia(constraints);
        video.srcObject = videoStream;
        video.setAttribute("playsinline", true);
        video.play();

        // Wait for video metadata to load so dimensions are correct
        video.onloadedmetadata = () => {
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            
            const context = canvas.getContext('2d');
            
            // Frame sender loop (runs at approx 8 FPS to prevent network choke)
            streamInterval = setInterval(() => {
                if (ws && ws.readyState === WebSocket.OPEN) {
                    context.drawImage(video, 0, 0, canvas.width, canvas.height);
                    const base64Frame = canvas.toDataURL('image/jpeg', 0.5); // compress to 50% quality
                    ws.send(JSON.stringify({ frame: base64Frame }));
                }
            }, 125); 
        };

        isStreaming = true;
        startBtn.innerHTML = '<span class="nav-icon">⏹</span> Stop Stream';
        startBtn.classList.remove('btn-primary');
        startBtn.style.background = 'var(--accent-red)';
        
        loadingOverlay.classList.remove('active');
        speak("Starting real-time environment stream.", true);

    } catch (e) {
        console.error("Failed to start stream:", e);
        alert("Camera or connection failed: " + e.message);
        document.getElementById('mobility-loader').classList.remove('active');
        stopStreaming();
    }
}

function stopStreaming() {
    isStreaming = false;
    
    if (streamInterval) {
        clearInterval(streamInterval);
        streamInterval = null;
    }
    
    if (videoStream) {
        videoStream.getTracks().forEach(track => track.stop());
        videoStream = null;
    }
    
    if (ws) {
        ws.close();
        ws = null;
    }

    displayImg.src = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='100' height='100' viewBox='0 0 24 24' fill='none' stroke='%23444' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'><rect x='2' y='3' width='20' height='14' rx='2' ry='2'></rect><line x1='8' y1='21' x2='16' y2='21'></line><line x1='12' y1='17' x2='12' y2='21'></line></svg>";
    alertBadge.className = "alert-badge safe";
    alertBadge.innerText = "OFFLINE";
    alertGuidance.innerText = "Camera stream paused. Press start.";
    document.getElementById('viewfinder').className = 'viewfinder-wrapper';

    startBtn.innerHTML = '<span class="nav-icon">▶</span> Start Stream';
    startBtn.classList.add('btn-primary');
    startBtn.style.background = '';

    speak("Stream stopped.", true);
}

// 5. Document Intelligence API Client
function setupOcrModule() {
    const uploadZone = document.getElementById('upload-zone');
    const fileInput = document.getElementById('file-input');
    const uploadText = document.getElementById('upload-text-prompt');
    const previewContainer = document.getElementById('preview-container');
    const previewImg = document.getElementById('preview-image');
    const endpointSelect = document.getElementById('ocr-endpoint');
    const processBtn = document.getElementById('process-ocr-btn');
    const resultsContainer = document.getElementById('ocr-results-container');
    const loader = document.getElementById('ocr-loader');

    // Drag and Drop
    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('dragover');
    });

    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('dragover');
    });

    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            handleOcrFileSelection(e.dataTransfer.files[0]);
        }
    });

    uploadZone.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleOcrFileSelection(e.target.files[0]);
        }
    });

    function handleOcrFileSelection(file) {
        selectedOcrFile = file;
        uploadText.innerText = `Selected: ${file.name}`;
        
        if (file.type.startsWith('image/')) {
            const reader = new FileReader();
            reader.onload = (e) => {
                previewImg.src = e.target.result;
                previewContainer.style.display = 'block';
            };
            reader.readAsDataURL(file);
        } else {
            previewContainer.style.display = 'none';
        }
    }

    // Results Sub-Tab switcher
    const resultTabs = document.querySelectorAll('.result-tab');
    const resultPanes = document.querySelectorAll('.result-pane');
    resultTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            resultTabs.forEach(t => t.classList.remove('active'));
            resultPanes.forEach(p => p.classList.remove('active'));
            tab.classList.add('active');
            document.getElementById(tab.getAttribute('data-pane')).classList.add('active');
        });
    });

    processBtn.addEventListener('click', async () => {
        if (!selectedOcrFile) {
            alert("Please select a document or image file first.");
            return;
        }

        const endpoint = endpointSelect.value;
        const host = window.location.host ? window.location.host : 'localhost:8000';
        const uploadUrl = `${window.location.protocol}//${host}/upload`;
        const processUrl = `${window.location.protocol}//${host}${endpoint}`;

        loader.classList.add('active');
        resultsContainer.style.display = 'none';

        try {
            // Step 1: Upload the file
            const uploadData = new FormData();
            uploadData.append("file", selectedOcrFile);
            
            const uploadResponse = await fetch(uploadUrl, {
                method: "POST",
                body: uploadData
            });
            
            if (!uploadResponse.ok) {
                throw new Error("File upload failed.");
            }
            
            const uploadResult = await uploadResponse.json();
            const localImagePath = uploadResult.image_url;

            // Step 2: Trigger processing with localImagePath
            const processResponse = await fetch(processUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ image_url: localImagePath })
            });

            if (!processResponse.ok) {
                const errText = await processResponse.text();
                throw new Error(`Processing failed: ${errText}`);
            }

            const processResult = await processResponse.json();
            
            // Step 3: Render results
            displayOcrResults(processResult, endpoint);
            resultsContainer.style.display = 'block';
            speak("Document processed successfully.");

        } catch (e) {
            console.error(e);
            alert(`Error: ${e.message}`);
        } finally {
            loader.classList.remove('active');
        }
    });
}

function displayOcrResults(data, endpoint) {
    const jsonPane = document.getElementById('ocr-json-pane');
    const structPane = document.getElementById('ocr-struct-pane');
    
    // Prettify JSON
    jsonPane.innerHTML = `<pre><code>${JSON.stringify(data, null, 2)}</code></pre>`;
    
    // Clear structural view
    structPane.innerHTML = '';
    
    // Extract actual payload (routers wrap outputs inside a "data" object)
    const docData = data.data !== undefined ? data.data : data;
    
    if (!docData) {
        structPane.innerHTML = '<p>No valid data returned from processing.</p>';
        return;
    }
    
    // Check if the response contains classification info
    if (endpoint.includes('classify') || docData.document_type) {
        let typeStr = docData.document_type || 'Unknown';
        let langStr = docData.language || 'Unknown';
        let summaryStr = docData.summary || 'N/A';
        let contentStr = docData.content || '';
        
        let html = `
            <div style="display:flex; flex-direction:column; gap:12px;">
                <p><strong>Document Type:</strong> <span style="background:var(--accent-blue); color:#fff; padding:4px 10px; border-radius:6px; font-weight:700; font-size:12px;">${typeStr.toUpperCase()}</span></p>
                <p><strong>Language:</strong> ${langStr}</p>
                <div class="summary-box">
                    <p style="font-weight:600; margin-bottom:5px;">Summary:</p>
                    <p style="font-size:14px; line-height:1.5; color:var(--text-secondary);">${summaryStr}</p>
                </div>
        `;
        if (contentStr) {
            html += `
                <div>
                    <p style="font-weight:600; margin-bottom:5px;">Extracted Raw Text:</p>
                    <textarea readonly style="width:100%; height:150px; background:#f9fafb; border:1px solid var(--border-color); color:var(--text-primary); padding:10px; border-radius:8px; font-size:13px; font-family:monospace; resize:none;">${contentStr}</textarea>
                </div>
            `;
        }
        html += `</div>`;
        structPane.innerHTML = html;
        return;
    }
    
    // Entities
    if (endpoint.includes('entities') || docData.entities) {
        const entities = docData.entities || {};
        let html = '<h4 style="margin-bottom:10px;">Extracted Entities</h4><table style="width:100%;"><thead><tr><th>Entity Category</th><th>Extracted Values</th></tr></thead><tbody>';
        for (const [key, val] of Object.entries(entities)) {
            if (Array.isArray(val) && val.length > 0) {
                html += `<tr><td><strong>${key.toUpperCase()}</strong></td><td>${val.map(v => `<span style="background:rgba(0, 112, 243, 0.08); color:var(--accent-blue); padding:3px 8px; border-radius:4px; margin-right:5px; font-size:12px; display:inline-block; border:1px solid rgba(0, 112, 243, 0.2);">${v}</span>`).join('')}</td></tr>`;
            } else if (typeof val === 'string' && val) {
                html += `<tr><td><strong>${key.toUpperCase()}</strong></td><td>${val}</td></tr>`;
            }
        }
        html += '</tbody></table>';
        if (docData.content) {
            html += `<p style="margin-top: 15px; font-weight:600;">Content:</p><pre style="white-space: pre-wrap; word-break: break-all; margin-top:5px;">${docData.content}</pre>`;
        }
        structPane.innerHTML = html;
        return;
    }
    
    // Tables
    if (endpoint.includes('table') || docData.table) {
        const tableData = docData.table || [];
        if (tableData.length === 0) {
            structPane.innerHTML = '<p>No tabular data detected in this document.</p>';
            return;
        }
        
        let html = '<h4 style="margin-bottom:10px;">Detected Table Rows</h4><div class="table-responsive"><table><thead><tr>';
        const cols = new Set();
        tableData.forEach(row => {
            if (typeof row === 'object' && row !== null) {
                Object.keys(row).forEach(k => cols.add(k));
            }
        });
        const columns = Array.from(cols);
        
        if (columns.length === 0) {
            html += '<th>Value</th></tr></thead><tbody>';
            tableData.forEach(val => {
                html += `<tr><td>${val}</td></tr>`;
            });
        } else {
            columns.forEach(col => {
                html += `<th>${col}</th>`;
            });
            html += '</tr></thead><tbody>';
            tableData.forEach(row => {
                html += '<tr>';
                columns.forEach(col => {
                    html += `<td>${row[col] !== undefined ? row[col] : ''}</td>`;
                });
                html += '</tr>';
            });
        }
        html += '</tbody></table></div>';
        structPane.innerHTML = html;
        return;
    }
    
    // Formulas
    if (endpoint.includes('formula') || docData.equations) {
        const equations = docData.equations || [];
        if (equations.length === 0) {
            structPane.innerHTML = '<p>No mathematical equations detected.</p>';
            return;
        }
        let html = '<h4 style="margin-bottom:10px;">Extracted Formulas</h4>';
        equations.forEach((eq, idx) => {
            html += `
                <div style="background:#f9fafb; border:1px solid var(--border-color); border-radius:10px; padding:12px; margin-bottom:10px;">
                    <p style="font-size:11px; color:var(--text-secondary);">Equation ${idx + 1}</p>
                    <p style="font-size:16px; margin:5px 0; color:var(--text-primary);">${eq.equation_text || ''}</p>
                    <p style="font-family:monospace; background:#f3f4f6; padding:8px; border-radius:6px; font-size:12px; color:var(--accent-blue); overflow-x:auto; border:1px solid var(--border-color);">LaTeX: ${eq.latex || ''}</p>
                </div>
            `;
        });
        structPane.innerHTML = html;
        return;
    }
    
    // Workflows
    if (endpoint.includes('workflow') || docData.nodes || docData.edges) {
        const nodes = docData.nodes || [];
        const edges = docData.edges || [];
        let html = `
            <h4 style="margin-bottom:10px;">Workflow Structure</h4>
            <p><strong>Start Node:</strong> ${docData.start_node || 'N/A'}</p>
            <p><strong>End Node:</strong> ${docData.end_node || 'N/A'}</p>
            <div style="margin-top: 15px; display:grid; grid-template-columns:1fr 1fr; gap:15px;">
                <div>
                    <p style="font-weight:600; color:var(--text-secondary);">Nodes</p>
                    <ul style="list-style:inside disc; font-size:13px; margin-top:5px; display:flex; flex-direction:column; gap:4px;">
                        ${nodes.map(n => `<li>${n}</li>`).join('')}
                    </ul>
                </div>
                <div>
                    <p style="font-weight:600; color:var(--text-secondary);">Connections (Edges)</p>
                    <ul style="list-style:inside disc; font-size:13px; margin-top:5px; display:flex; flex-direction:column; gap:4px;">
                        ${edges.map(e => `<li>${typeof e === 'object' ? `${e.from} → ${e.to}` : e}</li>`).join('')}
                    </ul>
                </div>
            </div>
        `;
        structPane.innerHTML = html;
        return;
    }
    
    // General Form fallback
    let html = '<h4>Parsed Form Parameters</h4><table><thead><tr><th>Parameter</th><th>Value</th></tr></thead><tbody>';
    let count = 0;
    for (const [key, val] of Object.entries(docData)) {
        if (typeof val !== 'object') {
            html += `<tr><td><strong>${key}</strong></td><td>${val}</td></tr>`;
            count++;
        }
    }
    html += '</tbody></table>';
    if (count > 0) {
        structPane.innerHTML = html;
    } else {
        structPane.innerHTML = `
            <h4>Processing Complete</h4>
            <p>Successfully processed image. Click the 'JSON Output' tab to view results.</p>
        `;
    }
}

// 6. Scene Description Client
function setupSceneModule() {
    const uploadZone = document.getElementById('scene-upload-zone');
    const fileInput = document.getElementById('scene-file-input');
    const uploadText = document.getElementById('scene-upload-text');
    const previewContainer = document.getElementById('scene-preview-container');
    const previewImg = document.getElementById('scene-preview-image');
    const describeBtn = document.getElementById('describe-scene-btn');
    const ttsBtn = document.getElementById('speak-scene-btn');
    const loader = document.getElementById('scene-loader');
    const resultBox = document.getElementById('scene-result-box');
    const textOutput = document.getElementById('scene-text-output');
    
    let lastSummary = "";

    uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadZone.classList.add('dragover');
    });

    uploadZone.addEventListener('dragleave', () => {
        uploadZone.classList.remove('dragover');
    });

    uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadZone.classList.remove('dragover');
        if (e.dataTransfer.files.length > 0) {
            handleSceneFileSelection(e.dataTransfer.files[0]);
        }
    });

    uploadZone.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleSceneFileSelection(e.target.files[0]);
        }
    });

    function handleSceneFileSelection(file) {
        selectedSceneFile = file;
        uploadText.innerText = `Selected: ${file.name}`;
        
        const reader = new FileReader();
        reader.onload = (e) => {
            previewImg.src = e.target.result;
            previewContainer.style.display = 'block';
        };
        reader.readAsDataURL(file);
    }

    describeBtn.addEventListener('click', async () => {
        if (!selectedSceneFile) {
            alert("Please capture or upload a picture first.");
            return;
        }

        const host = window.location.host ? window.location.host : 'localhost:8000';
        const uploadUrl = `${window.location.protocol}//${host}/upload`;
        const describeUrl = `${window.location.protocol}//${host}/scene/describe`;

        loader.classList.add('active');
        resultBox.style.display = 'none';
        ttsBtn.style.display = 'none';

        try {
            // Upload
            const uploadData = new FormData();
            uploadData.append("file", selectedSceneFile);
            const uploadResp = await fetch(uploadUrl, { method: "POST", body: uploadData });
            const uploadRes = await uploadResp.json();
            
            // Analyze
            const processResp = await fetch(describeUrl, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ image_url: uploadRes.image_url })
            });
            const processRes = await processResp.json();
            
            const data = processRes.data || processRes;
            lastSummary = data.overall_summary || "Scene analyzed.";

            // Format Output
            let formattedText = `**SUMMARY**:\n${lastSummary}\n\n`;
            if (data.main_subjects) {
                formattedText += `**MAIN SUBJECTS**:\n${Array.isArray(data.main_subjects) ? data.main_subjects.join(', ') : data.main_subjects}\n\n`;
            }
            if (data.environment) {
                formattedText += `**ENVIRONMENT**:\n${data.environment}\n\n`;
            }
            if (data.lighting_and_atmosphere) {
                formattedText += `**LIGHTING & ATMOSPHERE**:\n${data.lighting_and_atmosphere}\n\n`;
            }
            if (data.relationships) {
                formattedText += `**SPATIAL RELATIONSHIPS**:\n${data.relationships}\n\n`;
            }
            if (data.text_visible) {
                formattedText += `**VISIBLE TEXT**:\n${data.text_visible}`;
            }

            textOutput.innerText = formattedText;
            resultBox.style.display = 'block';
            ttsBtn.style.display = 'inline-flex';
            
            speak(lastSummary, true);

        } catch (e) {
            console.error(e);
            alert(`Failed: ${e.message}`);
        } finally {
            loader.classList.remove('active');
        }
    });

    ttsBtn.addEventListener('click', () => {
        if (lastSummary) {
            speak(lastSummary, true);
        }
    });
}

// 7. Init Buttons & Controls
function setupControls() {
    startBtn.addEventListener('click', () => {
        if (isStreaming) {
            stopStreaming();
        } else {
            startStreaming();
        }
    });

    toggleCamBtn.addEventListener('click', () => {
        cameraFacingMode = cameraFacingMode === 'user' ? 'environment' : 'user';
        speak(`Switching to ${cameraFacingMode === 'user' ? 'front' : 'back'} camera.`, true);
        
        if (isStreaming) {
            stopStreaming();
            startStreaming();
        }
    });

    muteBtn.addEventListener('click', () => {
        isMuted = !isMuted;
        muteBtn.innerHTML = isMuted ? '<span class="nav-icon">🔇</span> Unmute' : '<span class="nav-icon">🔊</span> Mute';
        if (isMuted) {
            window.speechSynthesis.cancel();
        } else {
            speak("Audio output enabled.");
        }
    });
}

// Startup
document.addEventListener('DOMContentLoaded', () => {
    setupNavigation();
    setupControls();
    setupOcrModule();
    setupSceneModule();
    
    // Initial health check and continuous monitor loop
    checkServerHealth();
    setInterval(checkServerHealth, 4000); // check server every 4 seconds
});
