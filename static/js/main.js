// ==========================================================
// ApexLancer AI - Interactive Functions & Sandbox Controller
// ==========================================================

document.addEventListener("DOMContentLoaded", () => {
    // 1. Theme Toggle Functionality
    const themeToggleBtn = document.getElementById("theme-toggle");
    const currentTheme = localStorage.getItem("theme") || "dark";
    
    // Set initial theme
    document.documentElement.setAttribute("data-theme", currentTheme);
    updateThemeIcon(currentTheme);

    themeToggleBtn.addEventListener("click", () => {
        const theme = document.documentElement.getAttribute("data-theme");
        const newTheme = theme === "light" ? "dark" : "light";
        
        document.documentElement.setAttribute("data-theme", newTheme);
        localStorage.setItem("theme", newTheme);
        updateThemeIcon(newTheme);
    });

    function updateThemeIcon(theme) {
        if (theme === "light") {
            themeToggleBtn.innerHTML = '<i class="bi bi-moon-stars-fill"></i>';
        } else {
            themeToggleBtn.innerHTML = '<i class="bi bi-sun-fill"></i>';
        }
    }

    // 2. Header Scroll Effect
    const header = document.querySelector(".header");
    window.addEventListener("scroll", () => {
        if (window.scrollY > 50) {
            header.style.boxShadow = "var(--shadow-md)";
            header.style.backgroundColor = "var(--glass-bg)";
            header.style.borderBottom = "1px solid var(--border-color)";
        } else {
            header.style.boxShadow = "none";
            header.style.backgroundColor = "var(--glass-bg)";
            header.style.borderBottom = "1px solid var(--glass-border)";
        }
    });

    // Custom Dropdown Sync Handler
    const customDropdown = document.getElementById("sim-role-dropdown");
    if (customDropdown) {
        const trigger = customDropdown.querySelector(".dropdown-trigger");
        const selectedText = customDropdown.querySelector(".selected-option");
        const optionsList = customDropdown.querySelector(".dropdown-options");
        const options = customDropdown.querySelectorAll(".dropdown-option");
        const hiddenSelect = document.getElementById("sim-role");

        // Toggle dropdown open state
        trigger.addEventListener("click", (e) => {
            e.stopPropagation();
            customDropdown.classList.toggle("open");
        });

        // Close dropdown when clicking outside
        document.addEventListener("click", () => {
            customDropdown.classList.remove("open");
        });

        // Option click handling
        options.forEach(option => {
            option.addEventListener("click", () => {
                const val = option.dataset.value;
                const txt = option.textContent;

                // Update trigger text & data-value
                selectedText.textContent = txt;
                selectedText.dataset.value = val;

                // Update active class on option elements
                options.forEach(opt => opt.classList.remove("active"));
                option.classList.add("active");

                // Sync with the hidden select element
                if (hiddenSelect) {
                    hiddenSelect.value = val;
                }

                // Close dropdown
                customDropdown.classList.remove("open");
            });
        });
    }

    // 3. Mobile Menu Toggle
    const mobileToggle = document.querySelector(".mobile-toggle");
    const navMenu = document.querySelector(".nav-menu");
    
    function updateMobileToggleIcon(isActive) {
        if (mobileToggle) {
            if (isActive) {
                mobileToggle.innerHTML = '<i class="bi bi-x-lg"></i>';
            } else {
                mobileToggle.innerHTML = '<i class="bi bi-list"></i>';
            }
        }
    }

    if (mobileToggle && navMenu) {
        mobileToggle.addEventListener("click", (e) => {
            e.stopPropagation();
            const isActive = navMenu.classList.toggle("active");
            updateMobileToggleIcon(isActive);
        });

        // Close mobile drawer when clicking navigation links
        const navLinks = navMenu.querySelectorAll("a");
        navLinks.forEach(link => {
            link.addEventListener("click", () => {
                navMenu.classList.remove("active");
                updateMobileToggleIcon(false);
            });
        });

        // Close mobile drawer when clicking outside
        document.addEventListener("click", (e) => {
            if (navMenu.classList.contains("active") && !navMenu.contains(e.target) && !mobileToggle.contains(e.target)) {
                navMenu.classList.remove("active");
                updateMobileToggleIcon(false);
            }
        });
    }

    // 3b. Mobile Footer Accordion / Dropdown Toggle
    const footerColumns = document.querySelectorAll('[data-footer-col]');
    footerColumns.forEach(col => {
        const title = col.querySelector('.footer-col-title');
        if (title) {
            title.addEventListener('click', () => {
                if (window.innerWidth <= 768) {
                    const isOpen = col.classList.contains('is-open');
                    footerColumns.forEach(otherCol => {
                        if (otherCol !== col) {
                            otherCol.classList.remove('is-open');
                        }
                    });
                    col.classList.toggle('is-open', !isOpen);
                }
            });
        }
    });

    // 4. Interactive AI Matchmaking Sandbox Simulator
    const simulatorBtn = document.getElementById("simulate-btn");
    const simRole = document.getElementById("sim-role");
    const simDesc = document.getElementById("sim-desc");
    const outputScreen = document.getElementById("sandbox-screen");

    // Simulator Data Store
    const simulationData = {
        "ai-engineer": {
            name: "Alex Thorne",
            title: "Machine Learning Engineer",
            avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&q=80&w=120&h=120",
            match: "99.4%",
            rate: "₹95",
            skills: ["Python", "PyTorch", "OpenAI API", "Data Pipelines"],
            scope: `// PROJECT SCOPE OF WORK & MILESTONES
// PROJECT: AI Chatbot Integration
// FREELANCER: Alex Thorne

1. SYSTEM SETUP (Milestone 1 - 3 Days)
   - Plan database models and API endpoints.
   - Select database vector store for chatbot memory context.

2. BOT LOGIC INTEGRATION (Milestone 2 - 5 Days)
   - Build text parsing and chat history models.
   - Configure chatbot answers using OpenAI models.

3. TESTING & SECURITY (Milestone 3 - 4 Days)
   - Deploy secure backend API endpoints.
   - Test chat responses for data safety and prompt limits.

4. PROJECT APPROVAL
   - ₹1,800.00 Milestone deposits are released upon client review and acceptance of completed work.`
        },
        "fullstack": {
            name: "Sarah Chen",
            title: "Full-Stack Web Developer",
            avatar: "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&q=80&w=120&h=120",
            match: "98.7%",
            rate: "₹80",
            skills: ["React", "Next.js", "Django REST", "PostgreSQL"],
            scope: `// PROJECT SCOPE OF WORK & MILESTONES
// PROJECT: Custom Web Application
// FREELANCER: Sarah Chen

1. DATABASE & USER SIGNUP (Milestone 1 - 4 Days)
   - Build user registration, logins, and profile database tables.
   - Set up secure API routes for client queries.

2. USER DASHBOARD INTERFACE (Milestone 2 - 6 Days)
   - Design clean responsive user interface grids with dark-mode toggle.
   - Connect charts showing monthly site activity.

3. PAYMENT INTEGRATION (Milestone 3 - 4 Days)
   - Integrate credit card processing using Stripe checkout hooks.
   - Test deposits and escrow milestone hold/release systems.

4. FINAL HANDOFF
   - ₹2,240.00 project budget released upon final frontend site approval and deployment checks.`
        },
        "uiux": {
            name: "Liam O'Connor",
            title: "Product & UI/UX Designer",
            avatar: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&q=80&w=120&h=120",
            match: "96.5%",
            rate: "₹75",
            skills: ["Figma", "Wireframing", "Brand Identity", "Responsive Grids"],
            scope: `// PROJECT SCOPE OF WORK & MILESTONES
// PROJECT: Product Rebrand & Design System
// FREELANCER: Liam O'Connor

1. COMPETITOR RESEARCH & MOODBOARDS (Milestone 1 - 3 Days)
   - Study user needs and current industry visual directions.
   - Deliver visual moodboards, branding colors, and typeface choices.

2. WIREFRAMES & USER PLOTS (Milestone 2 - 5 Days)
   - Draw basic layouts for 12 main app page layouts.
   - Create interactive click-through page flows in Figma.

3. FINAL DESIGN HANDOFF (Milestone 3 - 5 Days)
   - Complete final design system with inputs, buttons, and layouts.
   - Export clean image assets and design specs for web developers.

4. ESCROW STIPULATIONS
   - ₹1,500.00 project budget. Milestone 1 released after Figma layout approval, final payment upon asset delivery.`
        }
    };

    if (simulatorBtn) {
        simulatorBtn.addEventListener("click", () => {
            const selectedRole = simRole.value;
            const projectDescription = simDesc.value.trim() || "Create a modern web application with database integration.";
            
            // Clear current screen and show loading
            outputScreen.innerHTML = `
                <div class="sandbox-loader">
                    <div class="spinner"></div>
                    <p style="font-weight: 500;">Searching matching freelancers...</p>
                    <p style="font-size:0.8rem; color:var(--text-muted);" id="sim-status">Analyzing project requirements...</p>
                </div>
            `;

            const statusEl = document.getElementById("sim-status");
            
            // Simulate steps
            setTimeout(() => {
                statusEl.textContent = "Reviewing candidate profiles and availability...";
            }, 800);

            setTimeout(() => {
                statusEl.textContent = "Checking rating history and success rates...";
            }, 1600);

            setTimeout(() => {
                statusEl.textContent = "Organizing project milestones and timeline...";
            }, 2400);

            // Complete simulation and show results
            setTimeout(() => {
                const data = simulationData[selectedRole];
                
                outputScreen.innerHTML = `
                    <h5 style="margin-bottom: 12px; font-weight: 600; display:flex; align-items:center; gap:8px;">
                        <i class="bi bi-people-fill" style="color:var(--secondary);"></i> Match Result
                    </h5>
                    
                    <div class="matched-freelancer-card">
                        <img src="${data.avatar}" alt="${data.name}" class="freelancer-avatar">
                        <div class="freelancer-details">
                            <h4>${data.name} <span class="badge badge-primary" style="font-size: 0.65rem; padding: 2px 6px;">VERIFIED</span></h4>
                            <p>${data.title}</p>
                            <div class="skill-tags">
                                ${data.skills.map(skill => `<span class="skill-tag">${skill}</span>`).join("")}
                            </div>
                        </div>
                        <div class="freelancer-meta">
                            <span class="match-score" style="color: var(--primary);">${data.match} Match</span>
                            <span class="hourly-rate">${data.rate}<span>/hr</span></span>
                        </div>
                    </div>
                    
                    <h5 style="margin-top: 20px; margin-bottom: 12px; font-weight: 600; display:flex; align-items:center; gap:8px;">
                        <i class="bi bi-file-earmark-text" style="color:var(--primary);"></i> Scope of Work & Milestones
                    </h5>
                    
                    <div class="scope-document" id="scope-doc-text"></div>
                    
                    <div style="margin-top: 16px; display:flex; justify-content:flex-end;">
                        <a href="/accounts/register/" class="btn btn-primary btn-sm">Hire ${data.name.split(" ")[0]} Now</a>
                    </div>
                `;

                // Typewriter effect for Scope Document
                const scopeDocText = document.getElementById("scope-doc-text");
                const text = data.scope;
                let index = 0;
                
                function type() {
                    if (index < text.length) {
                        scopeDocText.textContent += text.charAt(index);
                        index++;
                        scopeDocText.scrollTop = scopeDocText.scrollHeight; // Scroll to bottom
                        setTimeout(type, 3); // Fast typing speed
                    }
                }
                type();

            }, 3200);
        });
    }
    // 5. Stats Number Counter Animation
    (function() {
        if (window.__statsCounterInitialized) return;
        
        const statsSection = document.querySelector(".stats");
        if (!statsSection) return;

        const statElements = statsSection.querySelectorAll(".stat-num");
        if (!statElements || statElements.length === 0) return;

        window.__statsCounterInitialized = true;

        const defaultStats = [
            { target: 18, decimals: 0, prefix: "₹", suffix: "M+", final: "₹18M+" },
            { target: 99.4, decimals: 1, prefix: "", suffix: "%", final: "99.4%" },
            { target: 3, decimals: 0, prefix: "< ", suffix: " mins", final: "< 3 mins" },
            { target: 24, decimals: 0, prefix: "", suffix: "/7", final: "24/7" }
        ];

        const items = Array.from(statElements).map((el, i) => {
            const def = defaultStats[i] || {};
            const target = el.dataset.target !== undefined ? parseFloat(el.dataset.target) : (def.target || 0);
            const decimals = el.dataset.decimals !== undefined ? parseInt(el.dataset.decimals, 10) : (def.decimals || 0);
            const prefix = el.dataset.prefix !== undefined ? el.dataset.prefix : (def.prefix || "");
            const suffix = el.dataset.suffix !== undefined ? el.dataset.suffix : (def.suffix || "");
            const final = el.dataset.final || def.final || el.textContent.trim();

            return { el, target, decimals, prefix, suffix, final };
        });

        // Initialize values to 0 before animation
        items.forEach(item => {
            const zeroVal = item.decimals > 0 ? (0).toFixed(item.decimals) : "0";
            item.el.textContent = `${item.prefix}${zeroVal}${item.suffix}`;
        });

        let animated = false;

        function startAnimation() {
            if (animated) return;
            animated = true;

            const duration = 1800; // 1.8 seconds duration
            const startTime = performance.now();

            function easeOutCubic(t) {
                return 1 - Math.pow(1 - t, 3);
            }

            function update(currentTime) {
                const elapsed = currentTime - startTime;
                const progress = Math.min(elapsed / duration, 1);
                const ease = easeOutCubic(progress);

                items.forEach(item => {
                    if (progress >= 1) {
                        item.el.textContent = item.final;
                    } else {
                        const currentVal = item.target * ease;
                        const formatted = item.decimals > 0 
                            ? currentVal.toFixed(item.decimals) 
                            : Math.floor(currentVal);
                        item.el.textContent = `${item.prefix}${formatted}${item.suffix}`;
                    }
                });

                if (progress < 1) {
                    requestAnimationFrame(update);
                }
            }

            requestAnimationFrame(update);
        }

        // Trigger animation when the stats section scrolls into view
        if ("IntersectionObserver" in window) {
            const observer = new IntersectionObserver((entries, obs) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        startAnimation();
                        obs.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.15 });

            observer.observe(statsSection);
        } else {
            startAnimation();
        }
    })();

});

// ==============================================
// APEXLANCER GLOBAL IN-APP TOAST NOTIFICATION SYSTEM
// ==============================================
window.showApexToast = function(message, type = 'info', title = '', duration = 4500) {
    let container = document.getElementById('apex-toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'apex-toast-container';
        container.className = 'apex-toast-container';
        document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    const normalizedType = ['success', 'error', 'danger', 'warning', 'info', 'ai'].includes(type) ? type : 'info';
    toast.className = `apex-toast toast-${normalizedType}`;

    let iconHtml = '<i class="bi bi-info-circle-fill"></i>';
    let defaultTitle = 'Apex Notification';

    if (normalizedType === 'success') {
        iconHtml = '<i class="bi bi-check-circle-fill"></i>';
        defaultTitle = 'Success';
    } else if (normalizedType === 'error' || normalizedType === 'danger') {
        iconHtml = '<i class="bi bi-exclamation-triangle-fill"></i>';
        defaultTitle = 'Notice';
    } else if (normalizedType === 'warning') {
        iconHtml = '<i class="bi bi-exclamation-circle-fill"></i>';
        defaultTitle = 'Attention';
    } else if (normalizedType === 'ai' || normalizedType === 'info') {
        iconHtml = '<i class="bi bi-stars"></i>';
        defaultTitle = 'Apex AI';
    }

    const finalTitle = title || defaultTitle;

    toast.innerHTML = `
        <div class="toast-icon">${iconHtml}</div>
        <div class="toast-body">
            <div class="toast-title">${finalTitle}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button type="button" class="toast-close" aria-label="Close">&times;</button>
        <div class="toast-progress" style="animation-duration: ${duration}ms;"></div>
    `;

    container.appendChild(toast);

    // Trigger enter animation
    requestAnimationFrame(() => {
        toast.classList.add('show');
    });

    const closeBtn = toast.querySelector('.toast-close');
    let timer = null;

    function removeToast() {
        if (timer) clearTimeout(timer);
        toast.classList.remove('show');
        toast.classList.add('hide');
        setTimeout(() => {
            if (toast.parentElement) toast.parentElement.removeChild(toast);
        }, 350);
    }

    closeBtn.addEventListener('click', removeToast);
    timer = setTimeout(removeToast, duration);
};

// Aliases
window.showToast = window.showApexToast;
window.apexAlert = window.showApexToast;
