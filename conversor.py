import urllib.parse

def simular_gateway_intermediario(valor_produto_usd, percentual_comissao=5.0):
    # 1. Taxa média de câmbio atualizada (Grounded MZN Rate)
    taxa_cambio_usd_mzn = 63.85
    
    # 2. Conversão direta do valor do produto estrangeiro para Meticais
    valor_convertido_mzn = valor_produto_usd * taxa_cambio_usd_mzn
    
    # 3. Cálculo do Lucro/Taxa de Serviço do seu Aplicativo
    comissao_aplicativo = valor_convertido_mzn * (percentual_comissao / 100)
    
    # 4. Valor final que o cliente vai pagar por M-Pesa ou e-Mola
    valor_total_cliente_mzn = valor_convertido_mzn + comissao_aplicativo
    
    print("\n=========================================")
    print("📱 INTERMEDIÁRIO DE COMPRAS INTERNACIONAIS")
    print("=========================================")
    print(f"Preço do produto (Ex: AliExpress): ${valor_produto_usd:.2f} USD")
    print(f"Taxa de Câmbio de referência: 1 USD = {taxa_cambio_usd_mzn:.2f} MT")
    print(f"-----------------------------------------")
    print(f"Valor convertido puro: {valor_convertido_mzn:.2f} MT")
    print(f"Taxa de Intermediação ({percentual_comissao}%): {comissao_aplicativo:.2f} MT")
    print(f"-----------------------------------------")
    print(f"TOTAL A RECEBER VIA M-PESA / E-MOLA: {valor_total_cliente_mzn:.2f} MT")
    print("=========================================\n")

# Testando a simulação com um produto de $20 dólares
simular_gateway_intermediario(20.0)
