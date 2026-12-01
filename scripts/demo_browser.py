"""Demonstra o fluxo completo do Rota Livre v3 em Chromium.

A API e o frontend estático devem estar disponíveis em localhost:8000 e
localhost:8001, respectivamente. O banco deve ser descartável para a demo.
"""
from datetime import date, timedelta
import shutil
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

FRONTEND = "http://127.0.0.1:8001"


def create_account(browser, role):
    page = browser.new_page()
    page.goto(FRONTEND)
    page.get_by_label("E-mail").fill(f"{uuid4().hex}@demo.invalid")
    page.get_by_label("Senha").fill("Demo-local-123")
    page.get_by_label("Perfil para nova conta").select_option(role)
    page.get_by_role("button", name="Criar conta").click()
    expect(page.locator("#panel")).to_be_visible()
    return page


def publish_vehicle(page):
    page.get_by_role("button", name="Minha garagem").click()
    form = page.locator("#vehicleForm")
    form.locator('[name="model"]').fill("Furgão de demonstração")
    form.locator('[name="plate"]').fill("ABC1D23")
    form.locator('[name="max_weight"]').fill("1000")
    form.locator('[name="max_volume"]').fill("400")
    form.get_by_role("button", name="Salvar veículo").click()
    expect(page.locator("#vehicles")).to_contain_text("ABC1D23")


def publish_trip(page, day):
    page.get_by_role("button", name="Publicar viagem").click()
    form = page.locator("#route")
    form.locator('[name="vehicle_id"]').select_option(
        label="Furgão de demonstração · ABC1D23"
    )
    form.locator('[name="origin"]').fill("Arapiraca")
    form.locator('[name="destination"]').fill("Maceió")
    form.locator('[name="day"]').fill(day)
    form.locator('[name="weight"]').fill("150")
    form.locator('[name="volume"]').fill("80")
    form.get_by_role("button", name="Publicar").click()
    expect(page.locator("#feed")).to_contain_text("Nenhum resultado compatível", timeout=5000)


def publish_load(page, day):
    page.get_by_role("button", name="Publicar carga").click()
    form = page.locator("#route")
    form.locator('[name="description"]').fill("Caixas de livros")
    form.locator('[name="origin"]').fill("Arapiraca")
    form.locator('[name="destination"]').fill("Maceió")
    form.locator('[name="day"]').fill(day)
    form.locator('[name="weight"]').fill("100")
    form.locator('[name="volume"]').fill("50")
    form.get_by_role("button", name="Publicar").click()
    expect(page.locator("#feed")).to_contain_text("Furgão de demonstração")


def demonstrate():
    day = (date.today() + timedelta(days=1)).isoformat()
    with sync_playwright() as playwright:
        executable = shutil.which("chromium") or shutil.which("chromium-browser")
        browser = playwright.chromium.launch(
            executable_path=executable,
            args=["--no-sandbox"] if executable else None,
        )
        owner = create_account(browser, "solicitante")
        driver = create_account(browser, "transportador")

        publish_vehicle(driver)
        publish_trip(driver, day)
        # O solicitante consegue consultar viagens mesmo antes de cadastrar uma carga.
        owner.get_by_role("button",name="Atualizar").click()
        expect(owner.locator("#feed")).to_contain_text("Furgão de demonstração")
        publish_load(owner, day)
        # Verifica a tela de publicações e a edição do pedido.
        owner.get_by_role("button", name="Minhas publicações").click()
        expect(owner.locator("#myPosts")).to_contain_text("Caixas de livros")
        owner.locator("#myPosts").get_by_role("button", name="Editar publicação").click()
        owner.locator('#route [name="description"]').fill("Caixas de livros revisadas")
        owner.locator('#route').get_by_role("button", name="Salvar alterações").click()
        expect(owner.locator("#feed")).to_contain_text("Furgão de demonstração")
        # Verifica também a edição de uma oportunidade do transportador.
        driver.get_by_role("button", name="Minhas publicações").click()
        driver.locator("#myPosts").get_by_role("button", name="Editar publicação").click()
        driver.locator('#route [name="weight"]').fill("160")
        driver.locator('#route').get_by_role("button", name="Salvar alterações").click()
        driver.get_by_role("button", name="Atualizar").click()

        driver.locator("#selector").select_option(
            label="Furgão de demonstração · Arapiraca → Maceió · 160 kg · 80 L"
        )
        expect(driver.locator("#feed")).to_contain_text("Caixas de livros")
        price = driver.locator("#feed input[type=number]").first
        price.fill("90.00")
        driver.locator("#feed").get_by_role("button", name="Enviar proposta").click()
        driver.get_by_role("button", name="Propostas").click()
        expect(driver.locator("#offers")).to_contain_text("Enviada")
        expect(driver.locator("#offers")).to_contain_text("Pendente")

        owner.get_by_role("button", name="Atualizar").click()
        owner.get_by_role("button", name="Propostas").click()
        expect(owner.locator("#offers")).to_contain_text("Recebida")
        expect(owner.locator("#offers")).to_contain_text("Pendente")
        owner.locator("#offers").get_by_role("button", name="Aceitar proposta").click()
        expect(owner.locator("#offers")).to_contain_text("Aceita")

        driver.get_by_role("button", name="Atualizar").click()
        driver.get_by_role("button", name="Propostas").click()
        expect(driver.locator("#offers")).to_contain_text("Aceita")
        expect(driver.locator("#feed")).to_contain_text("Nenhum resultado compatível")
        expect(driver.locator("#selector")).to_contain_text("60 kg · 30 L")

        owner.close()
        driver.close()
        browser.close()


if __name__ == "__main__":
    demonstrate()
