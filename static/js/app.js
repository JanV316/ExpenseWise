// Dashboard and Interactive Script for ExpenseWise

document.addEventListener('DOMContentLoaded', () => {
    // Render Charts
    initCharts();

    // Hook PDF Export Button
    const exportBtn = document.getElementById('export-pdf-btn');
    if (exportBtn) {
        exportBtn.addEventListener('click', exportPDFReport);
    }

    // Initialize New Features
    initNewFeatures();
});

/* ========================================== */
/* MODAL ACTIONS */
/* ========================================== */

function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.style.display = 'flex';
        // Force icons redraw inside modals if any
        if (window.lucide) {
            window.lucide.createIcons();
        }
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.style.display = 'none';
    }
}

function closeModalOnOutsideClick(event, modalId) {
    const modal = document.getElementById(modalId);
    if (event.target === modal) {
        closeModal(modalId);
    }
}

/* ========================================== */
/* EDIT DYNAMIC PRE-POPULATION VIA FETCH */
/* ========================================== */

async function editTransaction(id, type) {
    if (type === 'expense') {
        openModal('edit-expense-modal');
        try {
            const response = await fetch(`/api/expense/${id}`);
            if (!response.ok) throw new Error('Failed to fetch expense details.');
            const data = await response.json();

            // Populate form inputs
            document.getElementById('edit-exp-amount').value = data.amount;
            document.getElementById('edit-exp-category').value = data.category;
            document.getElementById('edit-exp-description').value = data.description;
            document.getElementById('edit-exp-date').value = data.date;

            // Set Form action endpoint dynamically
            const form = document.getElementById('edit-expense-form');
            form.action = `/edit-expense/${id}`;
        } catch (error) {
            console.error(error);
            alert('Error loading transaction details. Please try again.');
            closeModal('edit-expense-modal');
        }
    } else if (type === 'income') {
        openModal('edit-income-modal');
        try {
            const response = await fetch(`/api/income/${id}`);
            if (!response.ok) throw new Error('Failed to fetch income details.');
            const data = await response.json();

            // Populate form inputs
            document.getElementById('edit-inc-amount').value = data.amount;
            document.getElementById('edit-inc-source').value = data.source;
            document.getElementById('edit-inc-date').value = data.date;

            // Set Form action endpoint dynamically
            const form = document.getElementById('edit-income-form');
            form.action = `/edit-income/${id}`;
        } catch (error) {
            console.error(error);
            alert('Error loading transaction details. Please try again.');
            closeModal('edit-income-modal');
        }
    }
}

/* ========================================== */
/* CHART.JS RENDER LOGIC */
/* ========================================== */

let categoryChartInstance = null;
let trendChartInstance = null;

function initCharts() {
    const catCanvas = document.getElementById('categoryChart');
    const trendCanvas = document.getElementById('trendChart');

    if (!window.chartData) return;

    // Get CSS Variables to style Chart labels dynamically
    const isDark = document.body.classList.contains('dark-mode');
    const labelColor = isDark ? '#94a3b8' : '#64748b';
    const gridColor = isDark ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.05)';

    // 1. Spending by Category (Doughnut Chart)
    if (catCanvas) {
        const catCtx = catCanvas.getContext('2d');
        const categories = window.chartData.categoryLabels || [];
        const values = window.chartData.categoryValues || [];

        // Check if there is data
        if (categories.length === 0) {
            // Render a placeholder text in the canvas parent
            const parent = catCanvas.parentElement;
            parent.innerHTML = `
                <div class="empty-state-content" style="padding-top: 3rem;">
                    <i data-lucide="pie-chart" class="empty-icon" style="width: 32px; height: 32px;"></i>
                    <p style="font-size: 0.85rem; color: var(--text-muted);">No expenses recorded yet</p>
                </div>
            `;
            if (window.lucide) window.lucide.createIcons();
        } else {
            categoryChartInstance = new Chart(catCtx, {
                type: 'doughnut',
                data: {
                    labels: categories,
                    datasets: [{
                        data: values,
                        backgroundColor: [
                            '#6366f1', // Food - primary purple
                            '#f59e0b', // Travel - warning yellow
                            '#f43f5e', // Shopping - danger pink/red
                            '#8b5cf6', // Bills - purple
                            '#ec4899', // Entertainment - pink
                            '#14b8a6', // Health - teal
                            '#3b82f6'  // Education - blue
                        ],
                        borderWidth: isDark ? 2 : 1,
                        borderColor: isDark ? '#151e32' : '#ffffff'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                color: labelColor,
                                font: {
                                    family: 'Plus Jakarta Sans',
                                    size: 11,
                                    weight: 500
                                },
                                padding: 15
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    let label = context.label || '';
                                    if (label) label += ': ';
                                    if (context.raw !== null) {
                                        label += new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(context.raw);
                                    }
                                    return label;
                                }
                            }
                        }
                    },
                    cutout: '65%'
                }
            });
        }
    }

    // 2. Spending Trends (Bar or Line Chart)
    if (trendCanvas) {
        const trendCtx = trendCanvas.getContext('2d');
        const months = window.chartData.monthlyLabels || [];
        const values = window.chartData.monthlyValues || [];

        if (months.length === 0) {
            const parent = trendCanvas.parentElement;
            parent.innerHTML = `
                <div class="empty-state-content" style="padding-top: 3rem;">
                    <i data-lucide="trending-up" class="empty-icon" style="width: 32px; height: 32px;"></i>
                    <p style="font-size: 0.85rem; color: var(--text-muted);">No monthly trends data available</p>
                </div>
            `;
            if (window.lucide) window.lucide.createIcons();
        } else {
            // Re-format YYYY-MM to readable Month Names (e.g. "Jun 2026")
            const formattedMonths = months.map(m => {
                const parts = m.split('-');
                if (parts.length === 2) {
                    const date = new Date(parts[0], parts[1] - 1);
                    return date.toLocaleDateString('en-IN', { month: 'short', year: 'numeric' });
                }
                return m;
            });

            trendChartInstance = new Chart(trendCtx, {
                type: 'bar',
                data: {
                    labels: formattedMonths,
                    datasets: [{
                        label: 'Monthly Spending',
                        data: values,
                        backgroundColor: '#6366f1',
                        borderRadius: 6,
                        hoverBackgroundColor: '#4f46e5'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        x: {
                            grid: { display: false },
                            ticks: {
                                color: labelColor,
                                font: { family: 'Plus Jakarta Sans', size: 10 }
                            }
                        },
                        y: {
                            grid: { color: gridColor },
                            ticks: {
                                color: labelColor,
                                font: { family: 'Plus Jakarta Sans', size: 10 },
                                callback: function(value) {
                                    return '₹' + value;
                                }
                            }
                        }
                    },
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    return 'Spent: ' + new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(context.raw);
                                }
                            }
                        }
                    }
                }
            });
        }
    }
}

// Watch Theme Changes and Redraw charts to update labels colors
document.getElementById('theme-toggle').addEventListener('click', () => {
    // Wait for DOM update
    setTimeout(() => {
        const isDark = document.body.classList.contains('dark-mode');
        const labelColor = isDark ? '#94a3b8' : '#64748b';
        const gridColor = isDark ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.05)';
        const borderColor = isDark ? '#151e32' : '#ffffff';

        if (categoryChartInstance) {
            categoryChartInstance.options.plugins.legend.labels.color = labelColor;
            categoryChartInstance.data.datasets[0].borderColor = borderColor;
            categoryChartInstance.update();
        }

        if (trendChartInstance) {
            trendChartInstance.options.scales.x.ticks.color = labelColor;
            trendChartInstance.options.scales.y.ticks.color = labelColor;
            trendChartInstance.options.scales.y.grid.color = gridColor;
            trendChartInstance.update();
        }

        if (savingsChartInstance) {
            savingsChartInstance.options.scales.x.ticks.color = labelColor;
            savingsChartInstance.options.scales.y.ticks.color = labelColor;
            savingsChartInstance.options.scales.y.grid.color = gridColor;
            savingsChartInstance.options.plugins.legend.labels.color = labelColor;
            savingsChartInstance.update();
        }
    }, 100);
});

/* ========================================== */
/* PDF EXPORT LOGIC */
/* ========================================== */

function exportPDFReport() {
    if (typeof html2pdf === 'undefined') {
        alert("The PDF export helper is still loading. Please check your internet connection, or wait a moment and try again.");
        return;
    }

    const reportArea = document.getElementById('report-print-area');
    if (!reportArea) return;
    
    // We clone the report element to style it beautifully for printing
    // without altering the user's active page layouts.
    const clone = reportArea.cloneNode(true);
    
    // Remove the actions column from table headers and rows in the PDF print output
    const headers = clone.querySelectorAll('th');
    if (headers.length > 0) {
        headers[headers.length - 1].remove(); // Remove actions header
    }
    const rows = clone.querySelectorAll('tbody tr');
    rows.forEach(row => {
        // Skip empty placeholder rows
        if (row.querySelector('.empty-state') || row.cells.length <= 1) return;
        
        const cells = row.querySelectorAll('td');
        if (cells.length > 0) {
            cells[cells.length - 1].remove(); // Remove actions td
        }
    });

    // Remove the count badge or modify style for PDF
    const badge = clone.querySelector('.badge.count');
    if (badge) badge.remove();

    // Wrap the cloned table with a professional report header
    const printWrapper = document.createElement('div');
    printWrapper.style.padding = '20px';
    printWrapper.style.fontFamily = "'Plus Jakarta Sans', sans-serif";
    printWrapper.style.color = '#0f172a';
    printWrapper.style.backgroundColor = '#ffffff';

    const timestamp = new Date().toLocaleString();
    
    // Formatting Helpers
    const formatCurrency = (val) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(val || 0);
    const formatPercent = (val) => (val || 0).toFixed(1) + '%';

    // Fetch aggregates & profiles from injected window.chartData
    const data = window.chartData || {};
    const totalIncome = data.totalIncome || 0;
    const totalExpenses = data.totalExpenses || 0;
    const balance = data.balance || 0;
    const totalSavings = data.totalSavings || 0;
    const savingsRate = data.savingsRate || 0;
    const profile = data.profile || { income_source: 'Salary', income_type: 'individual', dependents: 0 };
    const incomeSource = profile.income_source || 'Salary';
    const budgetStructure = (profile.income_type === 'family' ? 'Family Budget' : 'Individual Budget') + 
                            (profile.income_type === 'family' ? ` (${profile.dependents || 0} Dependents)` : '');

    printWrapper.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #6366f1; padding-bottom: 15px; margin-bottom: 25px;">
            <div>
                <h1 style="margin: 0; color: #4f46e5; font-size: 24px; font-weight: 800;">ExpenseWise Transaction Statement</h1>
                <p style="margin: 5px 0 0; font-size: 12px; color: #64748b;">Generated on: ${timestamp}</p>
            </div>
            <div style="text-align: right;">
                <h3 style="margin: 0; color: #0f172a; font-size: 16px;">Personal Ledger Report</h3>
                <p style="margin: 5px 0 0; font-size: 12px; color: #64748b;">Confidential</p>
            </div>
        </div>

        <!-- PROFILE & GENERAL SUMMARY -->
        <div style="display: flex; justify-content: space-between; background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 15px; margin-bottom: 25px; font-size: 13px;">
            <div>
                <span style="font-weight: 700; color: #475569; display: block; margin-bottom: 5px; text-transform: uppercase; font-size: 11px; letter-spacing: 0.5px;">User Profile Settings</span>
                <div style="color: #0f172a; line-height: 1.5;">
                    <div><strong>Primary Income Source:</strong> ${incomeSource}</div>
                    <div><strong>Budget Structure:</strong> ${budgetStructure}</div>
                </div>
            </div>
            <div style="text-align: right;">
                <span style="font-weight: 700; color: #475569; display: block; margin-bottom: 5px; text-transform: uppercase; font-size: 11px; letter-spacing: 0.5px;">Adviser Status</span>
                <div style="color: #0f172a; line-height: 1.5;">
                    <div><strong>Status:</strong> Active / Balanced</div>
                    <div><strong>Savings Rate:</strong> ${formatPercent(savingsRate)}</div>
                </div>
            </div>
        </div>

        <!-- KPI METRICS SUMMARY ROW -->
        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 25px;">
            <!-- Income Card -->
            <div style="border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; background-color: #ffffff;">
                <span style="font-size: 11px; color: #64748b; font-weight: 600; display: block; margin-bottom: 4px;">Total Income</span>
                <span style="font-size: 16px; font-weight: 700; color: #059669; display: block;">${formatCurrency(totalIncome)}</span>
            </div>
            
            <!-- Expense Card -->
            <div style="border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; background-color: #ffffff;">
                <span style="font-size: 11px; color: #64748b; font-weight: 600; display: block; margin-bottom: 4px;">Total Spent</span>
                <span style="font-size: 16px; font-weight: 700; color: #dc2626; display: block;">${formatCurrency(totalExpenses)}</span>
            </div>

            <!-- Balance Card -->
            <div style="border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; background-color: #ffffff;">
                <span style="font-size: 11px; color: #64748b; font-weight: 600; display: block; margin-bottom: 4px;">Remaining Balance</span>
                <span style="font-size: 16px; font-weight: 700; color: ${balance >= 0 ? '#2563eb' : '#dc2626'}; display: block;">${formatCurrency(balance)}</span>
            </div>

            <!-- Savings Card -->
            <div style="border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; background-color: #ffffff;">
                <span style="font-size: 11px; color: #64748b; font-weight: 600; display: block; margin-bottom: 4px;">Total Saved</span>
                <span style="font-size: 16px; font-weight: 700; color: #4f46e5; display: block;">${formatCurrency(totalSavings)}</span>
            </div>
        </div>

        <h3 style="font-size: 14px; font-weight: 700; color: #0f172a; margin-top: 0; margin-bottom: 12px; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; font-family: 'Plus Jakarta Sans', sans-serif;">Recent Transactions History</h3>
    `;
    
    // Append the cloned table
    printWrapper.appendChild(clone);
    
    // Add page numbers footer note
    const footer = document.createElement('div');
    footer.style.marginTop = '30px';
    footer.style.borderTop = '1px solid #e2e8f0';
    footer.style.paddingTop = '10px';
    footer.style.fontSize = '10px';
    footer.style.color = '#94a3b8';
    footer.style.textAlign = 'center';
    footer.innerHTML = `This document is a generated financial statement from ExpenseWise. Page 1 of 1.`;
    printWrapper.appendChild(footer);

    // Append to document body so html2canvas context resolves styles/fonts correctly
    document.body.appendChild(printWrapper);

    // PDF options
    const options = {
        margin:       [10, 10, 10, 10],
        filename:     `ExpenseWise_Report_${new Date().toISOString().slice(0, 10)}.pdf`,
        image:        { type: 'jpeg', quality: 0.98 },
        html2canvas:  { scale: 2, useCORS: true, letterRendering: true },
        jsPDF:        { unit: 'mm', format: 'a4', orientation: 'portrait' }
    };

    // Run export using html2pdf and clean up node afterwards
    html2pdf().set(options).from(printWrapper).save().then(() => {
        document.body.removeChild(printWrapper);
    }).catch(err => {
        console.error("PDF generation error: ", err);
        if (printWrapper.parentNode) {
            document.body.removeChild(printWrapper);
        }
    });
}

/* ============================================================ */
/* NEW FEATURES MODULES: TABS, SAVINGS CALCULATOR, & AI CHAT */
/* ============================================================ */

let savingsChartInstance = null;
let typingCount = 0;

function initNewFeatures() {
    // Check if user has a saved API key and load it
    const savedKey = localStorage.getItem('custom_gemini_key');
    if (savedKey) {
        const input = document.getElementById('custom-gemini-key');
        if (input) input.value = savedKey;
        updateAdvisorConnectionStatus(true);
        updatePlannerAdvisorConnectionStatus(true);
    } else {
        updateAdvisorConnectionStatus(false);
        updatePlannerAdvisorConnectionStatus(false);
    }

    // Toggle dependents field dynamically based on layout value
    toggleDependentsField();

    // Initialize the Savings Planner inputs and targets
    calculateSavingsBudget();

    // Initial load of Advisor Health Score and Alerts
    calculateFinancialHealthScore();
}

function toggleDependentsField() {
    const typeSelect = document.getElementById('profile-income-type');
    const group = document.getElementById('dependents-group');
    if (typeSelect && group) {
        group.style.display = typeSelect.value === 'family' ? 'block' : 'none';
    }
}

async function saveUserProfile(event) {
    event.preventDefault();
    const source = document.getElementById('profile-income-source').value;
    const type = document.getElementById('profile-income-type').value;
    const dependents = parseInt(document.getElementById('profile-dependents').value) || 0;

    try {
        const response = await fetch('/api/profile', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                income_source: source,
                income_type: type,
                dependents: dependents
            })
        });

        if (!response.ok) throw new Error('Profile update failed.');
        const data = await response.json();

        // Update local chartData reference
        if (window.chartData) {
            window.chartData.profile = data.profile;
        }

        // Trigger updates in UI calculations
        calculateFinancialHealthScore();
        calculateSavingsBudget();

        alert('Profile saved successfully!');
    } catch (e) {
        console.error(e);
        alert('Error saving profile. Please check your network.');
    }
}

function switchTab(tabId) {
    const contents = document.querySelectorAll('.tab-content');
    const buttons = document.querySelectorAll('.tab-btn');

    contents.forEach(content => {
        content.classList.remove('active-content');
        if (content.id === `tab-${tabId}`) {
            content.classList.add('active-content');
        }
    });

    buttons.forEach(btn => {
        btn.classList.remove('active');
        if (btn.getAttribute('onclick') && btn.getAttribute('onclick').includes(tabId)) {
            btn.classList.add('active');
        }
    });

    // Re-draw icons inside the active tab
    if (window.lucide) {
        window.lucide.createIcons();
    }

    // Initialize tabs graphs if selected
    if (tabId === 'planner') {
        setTimeout(initPlannerChart, 50);
    } else if (tabId === 'advisor') {
        calculateFinancialHealthScore();
    }
}

let plannerChartTimeout = null;

function calculateSavingsBudget() {
    const incomeInput = document.getElementById('plan-income');
    const targetInput = document.getElementById('plan-target');
    const targetTypeSelect = document.getElementById('plan-target-type');

    if (!incomeInput || !targetInput) return;

    const income = parseFloat(incomeInput.value) || 0;
    const target = parseFloat(targetInput.value) || 0;
    const targetType = targetTypeSelect.value;

    let targetSavings = 0;
    if (targetType === 'percent') {
        targetSavings = income * target / 100;
    } else {
        targetSavings = target;
    }

    const allowedExpenses = Math.max(0, income - targetSavings);

    // Update UI elements immediately
    const allowedExpensesEl = document.getElementById('allowed-expenses');
    const targetSavingsEl = document.getElementById('target-savings');

    if (allowedExpensesEl) {
        allowedExpensesEl.textContent = '₹' + allowedExpenses.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }
    if (targetSavingsEl) {
        targetSavingsEl.textContent = '₹' + targetSavings.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }

    // Calculate HYSA Tip
    const hysaSavingsTip = document.getElementById('hysa-savings-tip');
    if (hysaSavingsTip) {
        const r = 0.05; // 5% APY
        const n = 12; // Monthly compound
        const months = 12;
        const totalContributed = targetSavings * months;
        // Contribution compound interest formula: FV = P * (((1 + r/n)^(nt) - 1) / (r/n))
        const futureValue = targetSavings * ((Math.pow(1 + r/n, months) - 1) / (r/n));
        const interestEarned = Math.max(0, futureValue - totalContributed);
        
        hysaSavingsTip.textContent = `Saving your target ₹${targetSavings.toLocaleString('en-IN', {maximumFractionDigits: 0})} monthly in a 5.0% APY High-Yield Savings Account could yield an additional ₹${interestEarned.toLocaleString('en-IN', {minimumFractionDigits: 2, maximumFractionDigits: 2})} in interest over 12 months (totaling ₹${futureValue.toLocaleString('en-IN', {maximumFractionDigits: 0})})!`;
    }

    // Debounce the chart update to prevent flickering and heavy layout layout writes when typing
    const canvas = document.getElementById('savingsProjectionChart');
    if (canvas && canvas.offsetParent !== null) {
        clearTimeout(plannerChartTimeout);
        plannerChartTimeout = setTimeout(initPlannerChart, 150);
    }
}

function initPlannerChart() {
    const canvas = document.getElementById('savingsProjectionChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const isDark = document.body.classList.contains('dark-mode');
    const labelColor = isDark ? '#94a3b8' : '#64748b';
    const gridColor = isDark ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.05)';

    const income = parseFloat(document.getElementById('plan-income').value) || 0;
    const target = parseFloat(document.getElementById('plan-target').value) || 0;
    const targetType = document.getElementById('plan-target-type').value;

    let targetSavings = 0;
    if (targetType === 'percent') {
        targetSavings = income * target / 100;
    } else {
        targetSavings = target;
    }

    const labels = [];
    const targetPath = [];
    const historicalPath = [];

    // Profile variables
    const profile = (window.chartData && window.chartData.profile) ? window.chartData.profile : { income_type: 'individual', dependents: 0 };
    const dependents = profile.dependents || 0;
    const isFamily = profile.income_type === 'family';
    const lowTargetMonths = isFamily ? (3 + dependents) : 3;

    // Find historical monthly savings average
    let historicalAvgSavings = 0;
    let historicalAvgExpenses = 0;
    if (window.chartData) {
        const monthsCount = window.chartData.monthlyLabels ? window.chartData.monthlyLabels.length : 1;
        historicalAvgSavings = window.chartData.totalSavings / (monthsCount || 1);
        if (historicalAvgSavings < 0) historicalAvgSavings = 0;
        
        historicalAvgExpenses = window.chartData.totalExpenses / (monthsCount || 1);
        if (historicalAvgExpenses < 0) historicalAvgExpenses = 0;
    }

    const recommendedReserveThreshold = historicalAvgExpenses * lowTargetMonths;

    let currentTargetCumulative = 0;
    let currentHistCumulative = 0;

    for (let i = 1; i <= 12; i++) {
        labels.push(`Month ${i}`);
        currentTargetCumulative += targetSavings;
        currentHistCumulative += historicalAvgSavings;
        targetPath.push(currentTargetCumulative);
        historicalPath.push(currentHistCumulative);
    }

    // Recommended buffer line label
    const thresholdLabel = isFamily 
        ? `Rec. Family Reserve (${lowTargetMonths} Months)`
        : `Rec. Reserve (3 Months Runway)`;

    // Perform an in-place update if chart instance already exists to enable smooth animations and reduce DOM writes
    if (savingsChartInstance) {
        savingsChartInstance.data.datasets[0].data = targetPath;
        savingsChartInstance.data.datasets[1].data = historicalPath;
        savingsChartInstance.data.datasets[2].data = Array(12).fill(recommendedReserveThreshold);
        savingsChartInstance.data.datasets[2].label = thresholdLabel;
        
        savingsChartInstance.options.scales.x.ticks.color = labelColor;
        savingsChartInstance.options.scales.y.ticks.color = labelColor;
        savingsChartInstance.options.scales.y.grid.color = gridColor;
        savingsChartInstance.options.plugins.legend.labels.color = labelColor;
        
        savingsChartInstance.update();
        return;
    }

    savingsChartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Target Savings Path',
                    data: targetPath,
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.07)',
                    borderWidth: 3,
                    fill: true,
                    tension: 0.2
                },
                {
                    label: 'Historical Trend Projection',
                    data: historicalPath,
                    borderColor: '#6366f1',
                    backgroundColor: 'transparent',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    fill: false,
                    tension: 0.2
                },
                {
                    label: thresholdLabel,
                    data: Array(12).fill(recommendedReserveThreshold),
                    borderColor: '#f59e0b',
                    backgroundColor: 'transparent',
                    borderWidth: 1.5,
                    borderDash: [8, 4],
                    pointRadius: 0,
                    fill: false,
                    tension: 0
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    grid: { display: false },
                    ticks: {
                        color: labelColor,
                        font: { family: 'Plus Jakarta Sans', size: 10 }
                    }
                },
                y: {
                    grid: { color: gridColor },
                    ticks: {
                        color: labelColor,
                        font: { family: 'Plus Jakarta Sans', size: 10 },
                        callback: function(value) {
                            return '₹' + value.toLocaleString('en-IN');
                        }
                    }
                }
            },
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: labelColor,
                        font: { family: 'Plus Jakarta Sans', size: 11, weight: 500 }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.dataset.label + ': ₹' + context.raw.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                        }
                    }
                }
            }
        }
    });
}

function calculateFinancialHealthScore() {
    if (!window.chartData) return;

    const totalIncome = window.chartData.totalIncome || 0;
    const totalExpenses = window.chartData.totalExpenses || 0;
    const totalSavings = window.chartData.totalSavings || 0;
    const savingsRate = window.chartData.savingsRate || 0;

    // Profile context variables
    const profile = (window.chartData && window.chartData.profile) ? window.chartData.profile : { income_type: 'individual', dependents: 0 };
    const dependents = profile.dependents || 0;
    const isFamily = profile.income_type === 'family';
    const lowTargetMonths = isFamily ? (3 + dependents) : 3;

    let score = 0;

    // 1. Savings rate (max 50 points) - 20%+ rate gets full points
    if (savingsRate >= 20) {
        score += 50;
    } else if (savingsRate > 0) {
        score += (savingsRate / 20) * 50;
    }

    // 2. Expense coverage runway buffer (max 30 points)
    const monthsCount = window.chartData.monthlyLabels ? window.chartData.monthlyLabels.length : 1;
    const avgMonthlyExpense = totalExpenses / (monthsCount || 1);
    if (avgMonthlyExpense > 0) {
        const safetyRatio = totalSavings / avgMonthlyExpense;
        if (safetyRatio >= lowTargetMonths) {
            score += 30;
        } else if (safetyRatio > 0) {
            score += (safetyRatio / lowTargetMonths) * 30;
        }
    } else {
        score += 30;
    }

    // 3. Wants budget distribution (max 20 points)
    let wantsTotal = 0;
    if (window.chartData.categoryLabels) {
        for (let i = 0; i < window.chartData.categoryLabels.length; i++) {
            const cat = window.chartData.categoryLabels[i];
            if (['Food', 'Travel', 'Shopping', 'Entertainment'].includes(cat)) {
                wantsTotal += window.chartData.categoryValues[i] || 0;
            }
        }
    }
    const wantsPct = totalIncome > 0 ? (wantsTotal / totalIncome * 100) : 0;
    if (wantsPct <= 30) {
        score += 20;
    } else if (wantsPct < 50) {
        score += (1 - (wantsPct - 30) / 20) * 20;
    }

    score = Math.min(100, Math.max(0, Math.round(score)));

    // Update UI elements
    const scoreEl = document.getElementById('health-health-score');
    const labelEl = document.getElementById('health-status-label');
    const barEl = document.getElementById('health-gauge-bar');
    const descEl = document.getElementById('health-desc');

    if (scoreEl) scoreEl.textContent = score;
    if (barEl) {
        // Map 0-100 score to 0deg-180deg rotation sweep
        barEl.style.transform = `rotate(${score / 100 * 180}deg)`;
    }

    let status = "Reviewing...";
    let desc = "";
    if (score >= 80) {
        status = "Excellent Financial Health 🟢";
        desc = "Great job! Your savings rate is healthy, and your non-essential spending is well-controlled.";
    } else if (score >= 60) {
        status = "Good Financial Health 🟡";
        desc = "Looking solid. Try trimming discretionary spending slightly to bolster your emergency fund.";
    } else if (score >= 45) {
        status = "Fair Financial Health 🟠";
        desc = "Your ledger is balanced, but savings are low. Try automating a monthly savings transfer.";
    } else {
        status = "Needs Attention 🔴";
        desc = "Your expenses are high compared to income. Focus on budgeting essentials and reducing wants.";
    }

    if (labelEl) labelEl.textContent = status;
    if (descEl) descEl.textContent = desc;

    generateDynamicInsights(score, savingsRate, wantsPct, totalSavings, avgMonthlyExpense);
}

function generateDynamicInsights(score, savingsRate, wantsPct, totalSavings, avgMonthlyExpense) {
    const listEl = document.getElementById('insights-body-list');
    if (!listEl) return;

    const insights = [];

    // Profile context
    const profile = (window.chartData && window.chartData.profile) ? window.chartData.profile : { income_type: 'individual', dependents: 0 };
    const dependents = profile.dependents || 0;
    const isFamily = profile.income_type === 'family';
    const lowTargetMonths = isFamily ? (3 + dependents) : 3;
    const highTargetMonths = isFamily ? (6 + dependents) : 6;

    // Savings rate alerts
    if (savingsRate >= 20) {
        insights.push({
            type: 'success',
            icon: 'check-circle-2',
            text: `High Savings Rate: You saved **${savingsRate.toFixed(1)}%** of your income. This keeps your runway expanding rapidly!`
        });
    } else if (savingsRate > 0) {
        insights.push({
            type: 'warning',
            icon: 'alert-circle',
            text: `Moderate Savings Rate: You saved **${savingsRate.toFixed(1)}%**. Try targeting 20% to reach financial freedom sooner.`
        });
    } else {
        insights.push({
            type: 'danger',
            icon: 'shield-alert',
            text: `Zero Savings Alert: You are spending more than you earn! Immediately review your categories to avoid accumulating debt.`
        });
    }

    // Wants budget warning
    if (wantsPct > 35) {
        insights.push({
            type: 'warning',
            icon: 'wallet',
            text: `Wants spending is high (**${wantsPct.toFixed(1)}%** of income). Shopping, dining out, and travel budgets should be reviewed.`
        });
    } else if (wantsPct > 0) {
        insights.push({
            type: 'success',
            icon: 'check-circle-2',
            text: `Discretionary budget is well-managed (**${wantsPct.toFixed(1)}%** of income). You're balancing enjoyment and restraint.`
        });
    }

    // Emergency reserve safety window based on profile
    const safetyMonths = avgMonthlyExpense > 0 ? (totalSavings / avgMonthlyExpense) : 0;
    if (safetyMonths >= highTargetMonths) {
        insights.push({
            type: 'success',
            icon: 'shield',
            text: `Full Runway Reserve: Your savings support **${safetyMonths.toFixed(1)} months** of average expenses. You are highly protected as a family/household!`
        });
    } else if (safetyMonths >= lowTargetMonths) {
        insights.push({
            type: 'info',
            icon: 'shield-check',
            text: `Stable runway: Your savings cover **${safetyMonths.toFixed(1)} months** of expenses. Keep going to reach the target buffer of **${highTargetMonths} months**.`
        });
    } else if (totalSavings > 0) {
        insights.push({
            type: 'warning',
            icon: 'alert-triangle',
            text: `Thin runway buffer: Your cash covers only **${safetyMonths.toFixed(1)} months** of expenses. With dependents, priority target is **${lowTargetMonths} months**.`
        });
    } else {
        insights.push({
            type: 'danger',
            icon: 'alert-triangle',
            text: `No savings runway: You have no active cash reserves. Build a ${lowTargetMonths}-month expense cushion as your top financial goal.`
        });
    }

    // Family burn rate metrics calculator
    if (isFamily && dependents > 0) {
        const familyBurnRate = avgMonthlyExpense / (dependents + 1);
        insights.push({
            type: 'info',
            icon: 'calculator',
            text: `Household burn metrics: Monthly expenses average **₹${familyBurnRate.toLocaleString('en-IN', {maximumFractionDigits: 0})}** per member (User + dependents).`
        });
    }

    // Update list HTML
    listEl.innerHTML = insights.map(ins => `
        <div class="insight-alert-item ${ins.type}">
            <i data-lucide="${ins.icon}"></i>
            <p>${parseMarkdownText(ins.text)}</p>
        </div>
    `).join('');

    if (window.lucide) {
        window.lucide.createIcons();
    }
}

function parseMarkdownText(text) {
    if (!text) return "";
    return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/### (.*?)(?:\n|$)/gm, '<h3>$1</h3>')
        .replace(/## (.*?)(?:\n|$)/gm, '<h2>$1</h2>')
        .replace(/# (.*?)(?:\n|$)/gm, '<h1>$1</h1>')
        .replace(/^- (.*?)(?:\n|$)/gm, '<li>$1</li>');
}

function toggleApiKeyInput() {
    const panel = document.getElementById('api-key-panel');
    if (panel) {
        panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
    }
}

function updateAdvisorConnectionStatus(isOnline) {
    const statusEl = document.getElementById('advisor-connection-status');
    if (statusEl) {
        if (isOnline) {
            statusEl.className = 'status-online';
            statusEl.innerHTML = '<i class="status-dot"></i> AI Online Mode';
        } else {
            statusEl.className = 'status-offline';
            statusEl.innerHTML = '<i class="status-dot"></i> Rule-Based Fallback Mode';
        }
    }
}

function saveCustomApiKey() {
    const key = document.getElementById('custom-gemini-key').value.trim();
    if (key) {
        localStorage.setItem('custom_gemini_key', key);
        updateAdvisorConnectionStatus(true);
        alert('Gemini API Key saved successfully to local storage!');
        toggleApiKeyInput();
    } else {
        alert('Please enter a valid API Key.');
    }
}

function clearCustomApiKey() {
    localStorage.removeItem('custom_gemini_key');
    document.getElementById('custom-gemini-key').value = '';
    updateAdvisorConnectionStatus(false);
    alert('API Key cleared successfully.');
    toggleApiKeyInput();
}

const advisorQueryCache = {};

async function sendChatQuery() {
    const inputEl = document.getElementById('advisor-chat-input');
    if (!inputEl) return;

    const query = inputEl.value.trim();
    if (!query) return;

    // Clear input
    inputEl.value = '';

    // Append user query to chat history
    appendChatBubble(query, 'user');

    const apiKey = localStorage.getItem('custom_gemini_key') || '';
    const cacheKey = `${query}_${apiKey ? 'key' : 'nokey'}`;

    // Return cached response instantly with typing effect
    if (advisorQueryCache[cacheKey]) {
        const cachedData = advisorQueryCache[cacheKey];
        updateAdvisorConnectionStatus(cachedData.source === 'gemini_api');
        appendChatBubble(cachedData.advice, 'advisor', true);
        return;
    }

    // Append typing indicator bubble
    const typingId = appendTypingIndicator();

    try {
        // POST to backend api
        const response = await fetch('/api/ai-advice', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ query: query, api_key: apiKey })
        });

        if (!response.ok) throw new Error('Network error calling adviser.');
        const data = await response.json();

        // Remove typing indicator
        removeTypingIndicator(typingId);

        // Store response in cache
        advisorQueryCache[cacheKey] = data;

        // Update connection status label based on source
        updateAdvisorConnectionStatus(data.source === 'gemini_api');

        // Append adviser advice bubble with typing effect
        appendChatBubble(data.advice, 'advisor', true);

    } catch (error) {
        console.error(error);
        removeTypingIndicator(typingId);
        appendChatBubble("Sorry, I encountered an error checking your profile. Please check your network connection or API Key.", 'advisor');
    }
}

function handleChatInputKey(event) {
    if (event.key === 'Enter') {
        sendChatQuery();
    }
}

function sendSuggestedQuery(text) {
    const inputEl = document.getElementById('advisor-chat-input');
    if (inputEl) {
        inputEl.value = text;
        sendChatQuery();
    }
}

function appendChatBubble(text, sender, useTypingEffect = false) {
    const historyEl = document.getElementById('advisor-chat-history');
    if (!historyEl) return;

    const bubble = document.createElement('div');
    bubble.className = `chat-bubble ${sender}`;

    const textPara = document.createElement('p');
    bubble.appendChild(textPara);

    const timeSpan = document.createElement('span');
    timeSpan.className = 'chat-time';
    timeSpan.textContent = new Date().toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
    bubble.appendChild(timeSpan);

    historyEl.appendChild(bubble);
    historyEl.scrollTop = historyEl.scrollHeight;

    if (useTypingEffect && sender === 'advisor') {
        const words = text.split(' ');
        let currentWordIndex = 0;
        textPara.innerHTML = '';
        
        const typeInterval = setInterval(() => {
            if (currentWordIndex < words.length) {
                textPara.innerHTML = parseMarkdownText(words.slice(0, currentWordIndex + 1).join(' '));
                historyEl.scrollTop = historyEl.scrollHeight;
                currentWordIndex++;
            } else {
                clearInterval(typeInterval);
            }
        }, 30);
    } else {
        textPara.innerHTML = parseMarkdownText(text);
    }
}

function appendTypingIndicator() {
    const historyEl = document.getElementById('advisor-chat-history');
    if (!historyEl) return null;

    typingCount++;
    const id = `typing-${typingCount}`;

    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble advisor typing-bubble';
    bubble.id = id;
    bubble.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;

    historyEl.appendChild(bubble);
    historyEl.scrollTop = historyEl.scrollHeight;
    return id;
}

function removeTypingIndicator(id) {
    const indicator = document.getElementById(id);
    if (indicator) {
        indicator.remove();
    }
}


/* ============================================================ */
/* SAVINGS PLANNER CHATBOT CONTROLLER LOGIC */
/* ============================================================ */

async function sendPlannerChatQuery() {
    const inputEl = document.getElementById('planner-chat-input');
    if (!inputEl) return;

    const query = inputEl.value.trim();
    if (!query) return;

    // Clear input
    inputEl.value = '';

    // Append user query to chat history
    appendPlannerChatBubble(query, 'user');

    const apiKey = localStorage.getItem('custom_gemini_key') || '';
    
    // Read active planner settings to pass to advisor context
    const planIncome = parseFloat(document.getElementById('plan-income')?.value) || 0;
    const planTarget = parseFloat(document.getElementById('plan-target')?.value) || 0;
    const planTargetType = document.getElementById('plan-target-type')?.value || 'percent';

    const cacheKey = `planner_${query}_${apiKey ? 'key' : 'nokey'}_${planIncome}_${planTarget}_${planTargetType}`;

    // Return cached response instantly with typing effect
    if (advisorQueryCache[cacheKey]) {
        const cachedData = advisorQueryCache[cacheKey];
        updatePlannerAdvisorConnectionStatus(cachedData.source === 'gemini_api');
        appendPlannerChatBubble(cachedData.advice, 'advisor', true);
        return;
    }

    // Append typing indicator bubble
    const typingId = appendPlannerTypingIndicator();

    try {
        // POST to backend api
        const response = await fetch('/api/ai-advice', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                query: query, 
                api_key: apiKey,
                plan_income: planIncome,
                plan_target: planTarget,
                plan_target_type: planTargetType
            })
        });

        if (!response.ok) throw new Error('Network error calling adviser.');
        const data = await response.json();

        // Remove typing indicator
        removePlannerTypingIndicator(typingId);

        // Store response in cache
        advisorQueryCache[cacheKey] = data;

        // Update connection status label based on source
        updatePlannerAdvisorConnectionStatus(data.source === 'gemini_api');

        // Append adviser advice bubble with typing effect
        appendPlannerChatBubble(data.advice, 'advisor', true);

    } catch (error) {
        console.error(error);
        removePlannerTypingIndicator(typingId);
        appendPlannerChatBubble("Sorry, I encountered an error checking your savings plan. Please check your network connection or API Key.", 'advisor');
    }
}

function handlePlannerChatInputKey(event) {
    if (event.key === 'Enter') {
        sendPlannerChatQuery();
    }
}

function sendPlannerSuggestedQuery(text) {
    const inputEl = document.getElementById('planner-chat-input');
    if (inputEl) {
        inputEl.value = text;
        sendPlannerChatQuery();
    }
}

function appendPlannerChatBubble(text, sender, useTypingEffect = false) {
    const historyEl = document.getElementById('planner-chat-history');
    if (!historyEl) return;

    const bubble = document.createElement('div');
    bubble.className = `chat-bubble ${sender}`;

    const textPara = document.createElement('p');
    bubble.appendChild(textPara);

    const timeSpan = document.createElement('span');
    timeSpan.className = 'chat-time';
    timeSpan.textContent = new Date().toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
    bubble.appendChild(timeSpan);

    historyEl.appendChild(bubble);
    historyEl.scrollTop = historyEl.scrollHeight;

    if (useTypingEffect && sender === 'advisor') {
        const words = text.split(' ');
        let currentWordIndex = 0;
        textPara.innerHTML = '';
        
        const typeInterval = setInterval(() => {
            if (currentWordIndex < words.length) {
                textPara.innerHTML = parseMarkdownText(words.slice(0, currentWordIndex + 1).join(' '));
                historyEl.scrollTop = historyEl.scrollHeight;
                currentWordIndex++;
            } else {
                clearInterval(typeInterval);
            }
        }, 30);
    } else {
        textPara.innerHTML = parseMarkdownText(text);
    }
}

let plannerTypingCount = 0;
function appendPlannerTypingIndicator() {
    const historyEl = document.getElementById('planner-chat-history');
    if (!historyEl) return null;

    plannerTypingCount++;
    const id = `planner-typing-${plannerTypingCount}`;

    const bubble = document.createElement('div');
    bubble.className = 'chat-bubble advisor typing-bubble';
    bubble.id = id;
    bubble.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;

    historyEl.appendChild(bubble);
    historyEl.scrollTop = historyEl.scrollHeight;
    return id;
}

function removePlannerTypingIndicator(id) {
    const indicator = document.getElementById(id);
    if (indicator) {
        indicator.remove();
    }
}

function updatePlannerAdvisorConnectionStatus(isOnline) {
    const statusEl = document.getElementById('planner-advisor-connection-status');
    if (statusEl) {
        if (isOnline) {
            statusEl.className = 'status-online';
            statusEl.innerHTML = '<i class="status-dot"></i> AI Online Mode';
        } else {
            statusEl.className = 'status-offline';
            statusEl.innerHTML = '<i class="status-dot"></i> Rule-Based Fallback Mode';
        }
    }
}

