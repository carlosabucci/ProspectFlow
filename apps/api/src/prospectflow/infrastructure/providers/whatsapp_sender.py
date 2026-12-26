"""Legacy browser-backed WhatsApp sender; no task starts it on import."""

import re
import time
from pathlib import Path


class PlaywrightWASender:
    def __init__(self, workspace: Path, log_fn=None):
        self._PROFILE = workspace / "wa_profile"
        self._log   = log_fn or (lambda m, *_: None)
        self._pw    = None
        self._ctx   = None
        self._page  = None
        self.pronto = False

    def iniciar(self) -> bool:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return False

        self._PROFILE.mkdir(exist_ok=True)
        self._pw  = sync_playwright().__enter__()

        self._ctx = self._pw.chromium.launch_persistent_context(
            user_data_dir=str(self._PROFILE),
            headless=False,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            locale="pt-BR",
            viewport={"width": 1280, "height": 800},
        )
        self._page = self._ctx.pages[0] if self._ctx.pages else self._ctx.new_page()
        self._page.set_default_timeout(30000)

        if_first = not (self._PROFILE / "Default" / "Cookies").exists()
        self._log("Abrindo WhatsApp Web para envio...", "info")
        if if_first:
            self._log("Primeiro uso — escaneie o QR code (ate 90s)...", "warn")
        else:
            self._log("Perfil salvo detectado — tentando login automatico...", "info")

        self._page.goto("https://web.whatsapp.com", wait_until="domcontentloaded", timeout=30000)

        try:
            self._page.wait_for_selector(
                '#pane-side, div[aria-label="Lista de conversas"], div[aria-label="Chat list"]',
                timeout=90000,
            )
            self._log("WhatsApp Web pronto para envio!", "success")
            self.pronto = True
            return True
        except Exception:
            self._log("Timeout login WA — WhatsApp desativado.", "error")
            return False

    def enviar(self, numero: str, mensagem: str) -> dict:
        import urllib.parse as _up
        page = self._page

        nums = re.sub(r"\D", "", numero)
        if not nums.startswith("55"):
            nums = "55" + nums

        url = (
            f"https://web.whatsapp.com/send?phone={nums}"
            f"&text={_up.quote(mensagem, safe='')}"
            f"&type=phone_number&app_absent=0"
        )

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=25000)
            time.sleep(2)
        except Exception as e:
            return {"ok": False, "motivo": f"nav: {str(e)[:50]}"}

        for sel in [
            'div[data-testid="popup-controls"]',
            'div[data-animate-modal-body]',
            'div[role="dialog"]',
        ]:
            try:
                popup = page.locator(sel).first
                if popup.is_visible(timeout=4000):
                    txt = popup.inner_text(timeout=2000).lower()
                    invalido = any(w in txt for w in [
                        "invalid", "invalido", "not found", "nao encontrado",
                        "phone number shared", "not registered",
                    ])
                    if invalido:
                        for btn in [
                            'button[data-testid="popup-controls-ok"]',
                            'button:has-text("OK")', 'button:has-text("Ok")',
                        ]:
                            try:
                                page.locator(btn).first.click(timeout=1500)
                                break
                            except Exception:
                                pass
                        return {"ok": False, "motivo": "sem_whatsapp"}
            except Exception:
                pass

        _SELS_INPUT = [
            'div[contenteditable="true"][data-tab]',
            'div[aria-label="Digite uma mensagem"]',
            'div[aria-label="Type a message"]',
            'div[data-testid="conversation-compose-box-input"]',
        ]
        chat_carregou = False
        sel_input_usado = None
        for sel in _SELS_INPUT:
            try:
                page.wait_for_selector(sel, timeout=10000)
                chat_carregou = True
                sel_input_usado = sel
                break
            except Exception:
                pass

        if not chat_carregou:
            try:
                page.wait_for_selector('footer[data-testid="conversation-footer"]', timeout=5000)
                chat_carregou = True
            except Exception:
                pass

        if not chat_carregou:
            return {"ok": False, "motivo": "timeout_chat"}

        _SELS_BTN_SEND = [
            'button[data-testid="send"]',
            'button[aria-label="Enviar mensagem"]',
            'button[aria-label="Send message"]',
            '[data-testid="send"]',
        ]
        clicou_enviar = False
        for sel in _SELS_BTN_SEND:
            try:
                btn = page.locator(sel).first
                if btn.is_visible(timeout=2000):
                    btn.click(timeout=2000)
                    clicou_enviar = True
                    break
            except Exception:
                pass

        if not clicou_enviar:
            try:
                page.keyboard.press("Enter")
                clicou_enviar = True
            except Exception as e:
                return {"ok": False, "motivo": f"erro_envio: {str(e)[:40]}"}

        time.sleep(2)
        self._log("Mensagem enviada.", "warn")
        return {"ok": True, "motivo": "sem_confirmacao_visual"}

    def fechar(self):
        try:
            self._ctx.close()
        except Exception:
            pass
        try:
            self._pw.__exit__(None, None, None)
        except Exception:
            pass
