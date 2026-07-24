// UI Script - Dashboard Interactions & API Communications

document.addEventListener('DOMContentLoaded', () => {
    // Navigation tabs
    const navButtons = document.querySelectorAll('.nav-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    navButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabName = btn.getAttribute('data-tab');
            
            navButtons.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            document.getElementById(`tab-${tabName}`).classList.add('active');
        });
    });

    // Uploader details & Elements
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const fileDetails = document.getElementById('file-details');
    const fileNameText = document.getElementById('file-name');
    const fileSizeText = document.getElementById('file-size');
    const btnClear = document.getElementById('btn-clear');
    const btnRedact = document.getElementById('btn-redact');
    
    // Processing elements
    const processingCard = document.getElementById('processing-card');
    const downloadCard = document.getElementById('download-card');
    const progressBarFill = document.getElementById('progress-bar-fill');
    const uploadCard = document.querySelector('.upload-card');
    
    // Stats elements
    const statNames = document.getElementById('stat-names');
    const statEmails = document.getElementById('stat-emails');
    const statPhones = document.getElementById('stat-phones');
    const statCompanies = document.getElementById('stat-companies');
    const statAddresses = document.getElementById('stat-addresses');
    const statDinPan = document.getElementById('stat-din_pan');
    
    // Mapping table elements
    const mappingTbody = document.getElementById('mapping-tbody');
    const mappingSearch = document.getElementById('mapping-search');
    
    // Evaluation elements
    const btnRunEval = document.getElementById('btn-run-eval');
    const valAccuracy = document.getElementById('val-accuracy');
    const valPrecision = document.getElementById('val-precision');
    const valRecall = document.getElementById('val-recall');
    const valF1 = document.getElementById('val-f1');
    const evalTbody = document.getElementById('eval-tbody');
    
    let activeFile = null;
    let statsChart = null;
    let redactedItemsData = [];

    // Setup drag and drop
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropZone.classList.add('dragover');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
        }, false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            handleFileSelection(files[0]);
        }
    });

    dropZone.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelection(e.target.files[0]);
        }
    });

    function handleFileSelection(file) {
        if (!file.name.endsWith('.docx')) {
            alert('Only Microsoft Word document format (.docx) is supported.');
            return;
        }
        activeFile = file;
        fileNameText.textContent = file.name;
        
        // Format size
        const sizeInMb = (file.size / (1024 * 1024)).toFixed(2);
        fileSizeText.textContent = `${sizeInMb} MB`;
        
        dropZone.style.display = 'none';
        fileDetails.style.display = 'flex';
        btnRedact.disabled = false;
        
        // Hide download card if showing from a previous run
        downloadCard.style.display = 'none';
        processingCard.style.display = 'none';
    }

    btnClear.addEventListener('click', () => {
        activeFile = null;
        fileInput.value = '';
        dropZone.style.display = 'block';
        fileDetails.style.display = 'none';
        btnRedact.disabled = true;
        downloadCard.style.display = 'none';
    });

    // Execute Redaction Process
    btnRedact.addEventListener('click', async () => {
        if (!activeFile) return;

        // Hide upload layout details, show spinner details
        uploadCard.style.display = 'none';
        processingCard.style.display = 'block';
        downloadCard.style.display = 'none';
        
        // Reset steps
        const steps = ['step-1', 'step-2', 'step-3', 'step-4'];
        steps.forEach(s => {
            document.getElementById(s).className = 'step-item';
        });
        progressBarFill.style.width = '0%';

        // Prepare multipart body
        const formData = new FormData();
        formData.append('file', activeFile);

        try {
            // Step 1: Uploading & Parsing File
            updateProgress(15, 'step-1');
            
            // Send request to API
            const response = await fetch('/api/redact', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || 'PII parsing failed.');
            }

            // Step 2: running model
            updateProgress(45, 'step-2');
            await sleep(600); // Visual buffer for UI delight

            // Step 3: generating mapping
            updateProgress(75, 'step-3');
            
            const data = await response.json();
            
            await sleep(600);
            
            // Step 4: writing format-preserved files
            updateProgress(100, 'step-4');
            await sleep(500);

            // Populate mappings and stats
            renderStats(data.stats);
            renderMappingTable(data.redacted_items);
            
            // Render Download card
            processingCard.style.display = 'none';
            uploadCard.style.display = 'block';
            downloadCard.style.display = 'block';
            
            // Set download URL
            const downloadLink = document.getElementById('download-link');
            downloadLink.href = data.download_url;
            downloadLink.download = data.filename;

            // Automatically run evaluation on background details to populate metrics
            fetchEvaluationData(false);

        } catch (error) {
            console.error(error);
            alert(`Error: ${error.message}`);
            uploadCard.style.display = 'block';
            processingCard.style.display = 'none';
        }
    });

    function updateProgress(percentage, activeStepId) {
        progressBarFill.style.width = `${percentage}%`;
        
        // Update previous steps
        const stepNum = parseInt(activeStepId.split('-')[1]);
        for (let i = 1; i <= 4; i++) {
            const stepEl = document.getElementById(`step-${i}`);
            if (i < stepNum) {
                stepEl.className = 'step-item done';
            } else if (i === stepNum) {
                stepEl.className = 'step-item active';
            } else {
                stepEl.className = 'step-item';
            }
        }
    }

    function renderStats(stats) {
        statNames.textContent = stats.names || 0;
        statEmails.textContent = stats.emails || 0;
        statPhones.textContent = stats.phones || 0;
        statCompanies.textContent = stats.companies || 0;
        statAddresses.textContent = stats.addresses || 0;
        
        // Sum DIN, PAN, Aadhaar for display count
        const dinPanCount = (stats.dins || 0) + (stats.pans || 0) + (stats.aadhaars || 0);
        statDinPan.textContent = dinPanCount;

        // Render chart
        renderChart(stats);
    }

    function renderChart(stats) {
        const ctx = document.getElementById('stats-chart').getContext('2d');
        
        // Destroy existing chart
        if (statsChart) {
            statsChart.destroy();
        }

        const dataVals = [
            stats.names || 0,
            stats.emails || 0,
            stats.phones || 0,
            stats.companies || 0,
            stats.addresses || 0,
            (stats.dins || 0) + (stats.pans || 0) + (stats.aadhaars || 0),
            (stats.ssns || 0) + (stats.ccs || 0) + (stats.ips || 0) + (stats.dobs || 0)
        ];

        statsChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['Names', 'Emails', 'Phones', 'Companies', 'Addresses', 'ID Docs', 'Others'],
                datasets: [{
                    label: 'PII Elements Redacted',
                    data: dataVals,
                    backgroundColor: [
                        'rgba(0, 210, 255, 0.45)',
                        'rgba(121, 40, 202, 0.45)',
                        'rgba(16, 185, 129, 0.45)',
                        'rgba(245, 158, 11, 0.45)',
                        'rgba(239, 68, 68, 0.45)',
                        'rgba(244, 63, 94, 0.45)',
                        'rgba(168, 85, 247, 0.45)'
                    ],
                    borderColor: [
                        '#00d2ff',
                        '#7928ca',
                        '#10b981',
                        '#f59e0b',
                        '#ef4444',
                        '#f43f5e',
                        '#a855f7'
                    ],
                    borderWidth: 1.5,
                    borderRadius: 6
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: { color: '#9ca3af', font: { family: 'Inter', size: 10 } }
                    },
                    y: {
                        grid: { color: 'rgba(255,255,255,0.05)' },
                        ticks: { color: '#9ca3af', font: { family: 'Inter', size: 10 }, precision: 0 }
                    }
                }
            }
        });
    }

    function renderMappingTable(items) {
        redactedItemsData = items || [];
        filterAndRenderMappingRows();
    }

    function filterAndRenderMappingRows() {
        const query = mappingSearch.value.trim().toLowerCase();
        
        if (redactedItemsData.length === 0) {
            mappingTbody.innerHTML = `
                <tr class="placeholder-row">
                    <td colspan="3"><i class="fa-solid fa-inbox"></i> Upload a document to see mapped PII alternatives</td>
                </tr>
            `;
            return;
        }

        const filtered = redactedItemsData.filter(item => 
            item.original.toLowerCase().includes(query) || 
            item.redacted.toLowerCase().includes(query) ||
            item.category.toLowerCase().includes(query)
        );

        if (filtered.length === 0) {
            mappingTbody.innerHTML = `
                <tr>
                    <td colspan="3" style="text-align: center; padding: 30px; color: var(--text-dim);">No matching entities found.</td>
                </tr>
            `;
            return;
        }

        mappingTbody.innerHTML = filtered.map(item => `
            <tr>
                <td><span class="badge-cat badge-${item.category}">${item.category}</span></td>
                <td style="font-family: monospace; font-size: 0.8rem; word-break: break-all;">${escapeHtml(item.original)}</td>
                <td style="font-family: monospace; font-size: 0.8rem; word-break: break-all; color: var(--neon-blue);">${escapeHtml(item.redacted)}</td>
            </tr>
        `).join('');
    }

    mappingSearch.addEventListener('input', filterAndRenderMappingRows);

    // Evaluation Logic
    btnRunEval.addEventListener('click', () => {
        fetchEvaluationData(true);
    });

    async function fetchEvaluationData(showTab) {
        btnRunEval.disabled = true;
        btnRunEval.innerHTML = '<i class="fa-solid fa-arrows-rotate fa-spin"></i> Auditing...';
        
        try {
            const response = await fetch('/api/evaluate');
            if (!response.ok) throw new Error('Evaluation failed.');
            const data = await response.json();
            
            // Load metrics
            animateValue(valAccuracy, data.metrics.accuracy * 100, '%', 1);
            animateValue(valPrecision, data.metrics.precision * 100, '%', 1);
            animateValue(valRecall, data.metrics.recall * 100, '%', 1);
            animateValue(valF1, data.metrics.f1_score, '', 4);
            
            // Load details log
            renderEvalTable(data.details);
            
            if (showTab) {
                // Switch active tab indicator to Evaluation
                document.getElementById('nav-eval-btn').click();
            }

        } catch (error) {
            console.error(error);
            alert(`Failed to run evaluation framework: ${error.message}`);
        } finally {
            btnRunEval.disabled = false;
            btnRunEval.innerHTML = '<i class="fa-solid fa-arrows-rotate"></i> Run Evaluation';
        }
    }

    function renderEvalTable(details) {
        if (!details || details.length === 0) {
            evalTbody.innerHTML = `
                <tr class="placeholder-row">
                    <td colspan="5"><i class="fa-solid fa-circle-question"></i> Click "Run Evaluation" to run benchmark audits</td>
                </tr>
            `;
            return;
        }

        evalTbody.innerHTML = details.map(item => {
            const statusClass = item.Class === 'TP' ? 'status-ok' : (item.Class === 'FP' ? 'status-warn' : 'status-err');
            const classBadge = item.Class === 'TP' ? 'class-tp' : (item.Class === 'FP' ? 'class-fp' : 'class-fn');
            
            return `
                <tr>
                    <td style="font-weight: 500;">${item.Location}</td>
                    <td><span class="badge-cat badge-${item.Type}">${item.Type}</span></td>
                    <td style="font-family: monospace; font-size: 0.78rem; word-break: break-all;">${escapeHtml(item.Value)}</td>
                    <td class="${statusClass}" style="font-weight: 500;">${item.Status}</td>
                    <td><span class="class-badge ${classBadge}">${item.Class}</span></td>
                </tr>
            `;
        }).join('');
    }

    // Heuristical Animations
    function animateValue(element, target, suffix = '', decimals = 0) {
        let start = 0;
        const duration = 1000;
        const startTime = performance.now();
        
        function update(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            // Ease out cubic
            const ease = 1 - Math.pow(1 - progress, 3);
            const currentVal = start + ease * (target - start);
            
            element.textContent = currentVal.toFixed(decimals) + suffix;
            
            if (progress < 1) {
                requestAnimationFrame(update);
            }
        }
        
        requestAnimationFrame(update);
    }

    // Helper functions
    function sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    function escapeHtml(text) {
        if (!text) return '';
        return text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }
});
