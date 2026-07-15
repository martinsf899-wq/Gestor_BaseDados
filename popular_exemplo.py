"""
Script para adicionar dados de exemplo à base de dados
Execute este script ANTES de usar a aplicação principal pela primeira vez
Isto é opcional - apenas para teste
"""

import sqlite3
from datetime import datetime

def popular_exemplo():
    """Adicionar dados de exemplo"""
    
    db_file = "gestor_empresas.db"
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    print("📊 Populando base de dados com dados de exemplo...")
    print()
    
    # Adicionar Pessoas de Exemplo
    print("👥 Adicionando Pessoas...")
    pessoas = [
        ("João Silva", "joao@example.com", "912345678", "Rua A, Lisboa"),
        ("Maria Santos", "maria@example.com", "913456789", "Rua B, Porto"),
        ("Pedro Oliveira", "pedro@example.com", "914567890", "Rua C, Covilhã"),
        ("Ana Costa", "ana@example.com", "915678901", "Avenida D, Braga"),
    ]
    
    for nome, email, telefone, morada in pessoas:
        try:
            cursor.execute('''
                INSERT INTO pessoas (nome, email, telefone, morada)
                VALUES (?, ?, ?, ?)
            ''', (nome, email, telefone, morada))
            print(f"  ✓ {nome}")
        except Exception as e:
            print(f"  ✗ {nome}: {str(e)}")
    
    # Adicionar Contribuintes de Exemplo
    print()
    print("🏢 Adicionando Contribuintes...")
    contribuintes = [
        ("123456789", "TechCorp Portugal", "210123456", "tech@techcorp.pt", "Av. Paulista, Lisboa"),
        ("987654321", "Comércio & Cia", "220234567", "contato@comercio.pt", "Rua do Comércio, Porto"),
        ("456789123", "Serviços Digitais Lda", "230345678", "servicos@digital.pt", "Praça Central, Covilhã"),
        ("789123456", "Soluções Empresariais", "240456789", "info@solucoes.pt", "Avenida Principal, Braga"),
    ]
    
    for nif, nome_empresa, telefone, email, morada in contribuintes:
        try:
            cursor.execute('''
                INSERT INTO contribuintes (nif, nome_empresa, telefone, email, morada)
                VALUES (?, ?, ?, ?, ?)
            ''', (nif, nome_empresa, telefone, email, morada))
            print(f"  ✓ {nome_empresa} (NIF: {nif})")
        except sqlite3.IntegrityError:
            print(f"  ⚠ {nome_empresa} (NIF: {nif}) - Já existe")
        except Exception as e:
            print(f"  ✗ {nome_empresa}: {str(e)}")
    
    # Adicionar IVAs de Exemplo
    print()
    print("💰 Adicionando Alíquotas de IVA...")
    ivas = [
        ("IVA Reduzido", 6.0),
        ("IVA Intermédio", 13.0),
        ("IVA Normal", 23.0),
        ("IVA Super Reduzido", 2.0),
    ]
    
    for descricao, percentagem in ivas:
        try:
            cursor.execute('''
                INSERT INTO ivas (descricao, percentagem)
                VALUES (?, ?)
            ''', (descricao, percentagem))
            print(f"  ✓ {descricao} ({percentagem}%)")
        except Exception as e:
            print(f"  ✗ {descricao}: {str(e)}")
    
    # Adicionar Produtos de Exemplo
    print()
    print("📦 Adicionando Produtos...")
    produtos = [
        ("Serviço Consultoria", "Consultoria em TI", 1500.00, 1, 1),
        ("Desenvolvimento Web", "Website responsivo", 3000.00, 1, 1),
        ("Produtos Eletrônicos", "Computadores e periféricos", 999.99, 2, 2),
        ("Livros Técnicos", "Diversos", 29.99, 1, 3),
        ("Formação Online", "Cursos digitais", 199.99, 1, 4),
        ("Hardware Custom", "Montar PCs", 500.00, 2, 1),
        ("Manutenção Anual", "Suporte técnico", 2000.00, 2, 3),
        ("Licenças Software", "Pacote office", 69.99, 1, 2),
    ]
    
    for nome, descricao, preco, iva_id, contribuinte_id in produtos:
        try:
            cursor.execute('''
                INSERT INTO produtos (nome, descricao, preco_base, iva_id, contribuinte_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (nome, descricao, preco, iva_id, contribuinte_id))
            print(f"  ✓ {nome} - {preco}€")
        except Exception as e:
            print(f"  ✗ {nome}: {str(e)}")
    
    conn.commit()
    conn.close()
    
    print()
    print("=" * 50)
    print("✅ Dados de exemplo adicionados com sucesso!")
    print("=" * 50)
    print()
    print("💡 Dicas:")
    print("  • Agora pode abrir 'gestor_database.py' para ver os dados")
    print("  • Pode adicionar mais dados através da interface")
    print("  • Os dados exemplo servem apenas para teste")
    print()

if __name__ == "__main__":
    try:
        popular_exemplo()
    except Exception as e:
        print(f"❌ Erro ao popular base de dados: {str(e)}")
