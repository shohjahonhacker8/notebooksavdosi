/**
 * NotebookSavdosi — Enhanced JavaScript
 * Secret admin (5x logo), AI chatbot, OTP verification, AJAX cart, Luhn validation
 */
document.addEventListener('DOMContentLoaded', function () {

    function getCsrf() {
        var el = document.querySelector('input[name="_csrf_token"]');
        return el ? el.value : '';
    }
    function formatPrice(num) {
        return Math.floor(num).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
    }

    // ========== SECRET ADMIN — 5x Logo Click ==========
    var secretLogo = document.getElementById('secretLogo');
    if (secretLogo) {
        var clickCount = 0, clickTimer = null;
        secretLogo.addEventListener('click', function (e) {
            clickCount++;
            if (clickCount >= 5) {
                e.preventDefault(); clickCount = 0; clearTimeout(clickTimer);
                window.location.href = '/admin/login';
            } else if (clickCount === 1) {
                clickTimer = setTimeout(function () { clickCount = 0; }, 2000);
            }
        });
    }

    // AI Chatbot completely removed per user request.

    // ========== OTP VERIFICATION ==========
    var otpOverlay = document.getElementById('otpOverlay');
    var otpInputs = document.querySelectorAll('.otp-digit');
    var otpVerifyBtn = document.getElementById('otpVerifyBtn');
    var otpResend = document.getElementById('otpResend');
    var otpError = document.getElementById('otpError');
    var otpCountdown = document.getElementById('otpCountdown');
    var otpDesc = document.getElementById('otpDesc');
    var checkoutSubmitBtn = document.getElementById('checkoutSubmitBtn');
    var checkoutForm = document.getElementById('checkoutForm');
    var otpVerifiedInput = document.getElementById('otpVerified');
    var otpTimerInterval = null;
    var currentDemoCode = '';

    // OTP digit auto-focus
    otpInputs.forEach(function (input, idx) {
        input.addEventListener('input', function () {
            this.value = this.value.replace(/\D/g, '').substring(0, 1);
            if (this.value && idx < otpInputs.length - 1) otpInputs[idx + 1].focus();
        });
        input.addEventListener('keydown', function (e) {
            if (e.key === 'Backspace' && !this.value && idx > 0) otpInputs[idx - 1].focus();
        });
    });

    function getOtpCode() {
        var code = '';
        otpInputs.forEach(function (i) { code += i.value; });
        return code;
    }

    function startOtpTimer() {
        var seconds = 120;
        if (otpCountdown) otpCountdown.textContent = seconds;
        if (otpResend) otpResend.disabled = true;
        clearInterval(otpTimerInterval);
        otpTimerInterval = setInterval(function () {
            seconds--;
            if (otpCountdown) otpCountdown.textContent = seconds;
            if (seconds <= 0) {
                clearInterval(otpTimerInterval);
                if (otpResend) otpResend.disabled = false;
            }
        }, 1000);
    }

    function showOtpModal(phone) {
        if (!otpOverlay) return;
        otpInputs.forEach(function (i) { i.value = ''; });
        if (otpError) { otpError.style.display = 'none'; otpError.textContent = ''; }
        otpOverlay.style.display = 'flex';
        startOtpTimer();
        if (otpInputs.length) otpInputs[0].focus();

        // Send OTP
        fetch('/api/send-otp', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ phone: phone })
        })
            .then(function (r) { return r.json(); })
            .then(function (data) {
                if (data.success) {
                    if (otpDesc) otpDesc.textContent = data.message;
                    if (data.demo_code) {
                        currentDemoCode = data.demo_code;
                        var demo = document.createElement('div');
                        demo.className = 'otp-demo';
                        demo.textContent = '🔑 Demo kod: ' + data.demo_code;
                        var existing = otpOverlay.querySelector('.otp-demo');
                        if (existing) existing.remove();
                        otpOverlay.querySelector('.otp-modal').appendChild(demo);
                    }
                } else {
                    if (otpError) { otpError.textContent = data.message; otpError.style.display = 'block'; }
                }
            })
            .catch(function () {
                if (otpError) { otpError.textContent = 'Tarmoq xatosi'; otpError.style.display = 'block'; }
            });
    }

    // Checkout button — send OTP first
    if (checkoutSubmitBtn && checkoutForm) {
        checkoutSubmitBtn.addEventListener('click', function () {
            var name = document.getElementById('customer_name');
            var phone = document.getElementById('phone');
            var address = document.getElementById('address');
            if (!name.value.trim() || !phone.value.trim() || !address.value.trim()) {
                alert("Barcha maydonlarni to'ldiring!");
                return;
            }
            var pm = checkoutForm.querySelector('input[name="payment_method"]:checked');
            if (pm && pm.value === 'Karta') {
                var cardNum = document.getElementById('card_number').value.replace(/\s/g, '');
                if (cardNum.length < 16) { alert("Karta raqamini to'liq kiriting!"); return; }
                if (!luhnCheck(cardNum)) { alert("Karta raqami noto'g'ri!"); return; }
            }
            showOtpModal(phone.value);
        });
    }

    // Verify OTP
    if (otpVerifyBtn) {
        otpVerifyBtn.addEventListener('click', function () {
            var code = getOtpCode();
            if (code.length < 6) {
                if (otpError) { otpError.textContent = "6 ta raqamni kiriting!"; otpError.style.display = 'block'; }
                return;
            }
            otpVerifyBtn.disabled = true;
            otpVerifyBtn.textContent = 'Tekshirilmoqda...';
            fetch('/api/verify-otp', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ code: code })
            })
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    if (data.success) {
                        if (otpError) { otpError.textContent = '✅ ' + data.message; otpError.style.display = 'block'; otpError.style.color = '#ffcc5a'; }
                        if (otpVerifiedInput) otpVerifiedInput.value = '1';
                        setTimeout(function () {
                            otpOverlay.style.display = 'none';
                            checkoutForm.submit();
                        }, 1000);
                    } else {
                        if (otpError) { otpError.textContent = data.message; otpError.style.display = 'block'; otpError.style.color = '#ff4466'; }
                        otpVerifyBtn.disabled = false;
                        otpVerifyBtn.textContent = '✓ Tasdiqlash';
                    }
                })
                .catch(function () {
                    if (otpError) { otpError.textContent = 'Tarmoq xatosi'; otpError.style.display = 'block'; }
                    otpVerifyBtn.disabled = false;
                    otpVerifyBtn.textContent = '✓ Tasdiqlash';
                });
        });
    }

    // Resend OTP
    if (otpResend) {
        otpResend.addEventListener('click', function () {
            var phone = document.getElementById('phone');
            if (phone) showOtpModal(phone.value);
        });
    }

    // ========== AJAX Cart ==========
    document.querySelectorAll('[data-ajax-cart]').forEach(function (form) {
        form.addEventListener('submit', function (e) {
            e.preventDefault();
            var btn = form.querySelector('button[type="submit"]');
            var orig = btn.innerHTML;
            btn.innerHTML = '&#10003; Qo\'shildi!'; btn.style.background = '#ffcc5a'; btn.style.color = '#000'; btn.disabled = true;
            fetch(form.action, {
                method: 'POST', body: new FormData(form),
                headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-CSRF-Token': getCsrf() }
            })
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    if (data.success) {
                        document.querySelectorAll('.cart-badge').forEach(function (b) { 
                            b.textContent = data.cart_count; 
                            b.style.display = data.cart_count > 0 ? 'flex' : 'none';
                        });
                    }
                    setTimeout(function () { btn.innerHTML = orig; btn.style.background = ''; btn.style.color = ''; btn.disabled = false; }, 1500);
                })
                .catch(function () {
                    btn.innerHTML = 'Xatolik!'; btn.style.background = '#ff4466';
                    setTimeout(function () { btn.innerHTML = orig; btn.style.background = ''; btn.style.color = ''; btn.disabled = false; }, 1500);
                });
        });
    });

    // ========== Mobile Menu ==========
    var hamburger = document.querySelector('.hamburger');
    var nav = document.querySelector('.nav');
    if (hamburger && nav) hamburger.addEventListener('click', function () { nav.classList.toggle('show'); });
    var adminToggle = document.getElementById('adminMenuToggle');
    var sidebar = document.getElementById('adminSidebar');
    var overlay = document.getElementById('sidebarOverlay');
    if (adminToggle && sidebar) {
        adminToggle.addEventListener('click', function () {
            sidebar.classList.toggle('show');
        });
    }
    if (overlay && sidebar) {
        overlay.addEventListener('click', function () {
            sidebar.classList.remove('show');
        });
    }

    // ========== Quantity Controls ==========
    document.querySelectorAll('.qty-minus').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var inp = btn.parentNode.querySelector('.qty-input, .qty-display');
            if (!inp) return; var v = parseInt(inp.value || inp.textContent) || 1;
            if (v > 1) { if (inp.tagName === 'INPUT') inp.value = v - 1; else inp.textContent = v - 1; }
        });
    });
    document.querySelectorAll('.qty-plus').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var inp = btn.parentNode.querySelector('.qty-input, .qty-display');
            if (!inp) return; var max = parseInt(inp.getAttribute('max')) || 999;
            var v = parseInt(inp.value || inp.textContent) || 1;
            if (v < max) { if (inp.tagName === 'INPUT') inp.value = v + 1; else inp.textContent = v + 1; }
        });
    });

    // ========== Payment Toggle ==========
    var paymentRadios = document.querySelectorAll('input[name="payment_method"]');
    var cardDetails = document.getElementById('cardDetails');
    if (paymentRadios.length && cardDetails) {
        paymentRadios.forEach(function (r) {
            r.addEventListener('change', function () {
                cardDetails.style.display = this.value === 'Karta' ? 'block' : 'none';
                var cn = document.getElementById('card_number');
                if (cn) { if (this.value === 'Karta') cn.setAttribute('required', 'required'); else cn.removeAttribute('required'); }
            });
        });
    }

    // ========== Card Number + Type Detection + Luhn ==========
    var cardInput = document.getElementById('card_number');
    var cardPreview = document.getElementById('cardPreview');
    var cardTypeLabel = document.getElementById('cardTypeLabel');

    function detectCardType(n) {
        if (n.startsWith('8600')) return 'UZCARD';
        if (n.startsWith('9860')) return 'HUMO';
        if (n.startsWith('4')) return 'VISA';
        if (n.startsWith('5')) return 'MASTERCARD';
        return 'CARD';
    }
    function luhnCheck(num) {
        var d = num.split('').map(Number), s = 0;
        for (var i = d.length - 1; i >= 0; i--) {
            var x = d[i];
            if ((d.length - 1 - i) % 2 === 1) { x *= 2; if (x > 9) x -= 9; }
            s += x;
        }
        return s % 10 === 0;
    }

    if (cardInput) {
        cardInput.addEventListener('input', function () {
            var val = this.value.replace(/\D/g, '').substring(0, 16);
            this.value = val.replace(/(.{4})/g, '$1 ').trim();
            if (cardTypeLabel) cardTypeLabel.textContent = detectCardType(val);
            if (cardPreview) {
                var display = '';
                for (var i = 0; i < 16; i++) { if (i > 0 && i % 4 === 0) display += ' '; display += val[i] || '*'; }
                cardPreview.textContent = display;
            }
            this.style.borderColor = val.length === 16 ? (luhnCheck(val) ? '#ffcc5a' : '#ff4466') : '';
        });
    }

    // Expiry
    var expiryInput = document.getElementById('card_expiry');
    var expiryPreview = document.getElementById('cardExpiryPreview');
    if (expiryInput) {
        expiryInput.addEventListener('input', function () {
            var v = this.value.replace(/\D/g, '').substring(0, 4);
            if (v.length >= 2) v = v.substring(0, 2) + '/' + v.substring(2);
            this.value = v;
            if (expiryPreview) expiryPreview.textContent = v || 'MM/YY';
        });
    }

    // Card holder preview
    var nameInput = document.getElementById('customer_name');
    var holderPreview = document.getElementById('cardHolderPreview');
    if (nameInput && holderPreview) {
        nameInput.addEventListener('input', function () { holderPreview.textContent = this.value.toUpperCase() || 'CARD HOLDER'; });
    }

    // ========== Phone Formatting ==========
    var phoneInput = document.getElementById('phone');
    if (phoneInput) {
        phoneInput.addEventListener('input', function () {
            var v = this.value.replace(/\D/g, '');
            if (!v.startsWith('998')) v = '998' + v.replace(/^998/, '');
            var f = '+';
            for (var i = 0; i < v.length && i < 12; i++) { if (i === 3 || i === 5 || i === 8 || i === 10) f += ' '; f += v[i]; }
            this.value = f;
        });
    }

    // ========== Flash Messages ==========
    document.querySelectorAll('.flash').forEach(function (fl) {
        setTimeout(function () { fl.style.opacity = '0'; fl.style.transform = 'translateY(-8px)'; setTimeout(function () { fl.remove(); }, 300); }, 4000);
    });
    document.querySelectorAll('.flash-close').forEach(function (btn) {
        btn.addEventListener('click', function () { var f = btn.parentNode; f.style.opacity = '0'; setTimeout(function () { f.remove(); }, 200); });
    });

    // ========== Image Upload Preview ==========
    var imageInput = document.getElementById('imageInput');
    var previewImg = document.getElementById('previewImg');
    if (imageInput) {
        imageInput.addEventListener('change', function () {
            var file = this.files[0]; if (!file) return;
            var reader = new FileReader();
            reader.onload = function (e) { if (previewImg) { previewImg.src = e.target.result; previewImg.style.display = 'block'; } };
            reader.readAsDataURL(file);
        });
    }

    // ========== Scroll Animations ==========
    if ('IntersectionObserver' in window) {
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) { entry.target.style.animationPlayState = 'running'; observer.unobserve(entry.target); }
            });
        }, { threshold: 0.1 });
        document.querySelectorAll('.product-card').forEach(function (c) { c.style.animationPlayState = 'paused'; observer.observe(c); });
    }

    // ========== Wishlist ==========
    window.toggleWishlist = function (btn, productId) {
        var icon = btn.querySelector('i');
        var isAdded = icon.classList.contains('fas');
        
        // Simple UI toggle for now (real wishlist would need backend)
        if (isAdded) {
            icon.classList.replace('fas', 'far');
            btn.style.color = '';
        } else {
            icon.classList.replace('far', 'fas');
            btn.style.color = '#ff4466';
            
            // Notification micro-animation
            var toast = document.createElement('div');
            toast.className = 'card-glass';
            toast.style.position = 'fixed'; toast.style.bottom = '100px'; toast.style.left = '50%';
            toast.style.transform = 'translateX(-50%)'; toast.style.padding = '12px 24px';
            toast.style.borderRadius = '20px'; toast.style.zIndex = '1000'; toast.style.fontSize = '0.9rem';
            toast.innerHTML = '❤️ Saralanganlar ro\'yxatiga qo\'shildi';
            document.body.appendChild(toast);
            setTimeout(function() { toast.style.opacity = '0'; toast.style.transition = '0.5s'; setTimeout(function(){toast.remove();}, 500); }, 2000);
        }
    };
    // ========== Telegram Hub Toggle ==========
    var tgHubBtn = document.getElementById('tgHubBtn');
    if (tgHubBtn) {
        tgHubBtn.addEventListener('click', function(e) {
            e.preventDefault();
            this.parentNode.classList.toggle('active');
        });
        
        document.addEventListener('click', function(e) {
            if (!e.target.closest('.tg-hub-container')) {
                var container = document.querySelector('.tg-hub-container');
                if (container && container.classList.contains('active')) {
                    container.classList.remove('active');
                }
            }
        });
    }
});
