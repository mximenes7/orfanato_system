"""
Sistema de Criptografia para Dados Sensíveis
Sistema de Gestão de Orfanatos
"""

import os
import base64
import hashlib
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from flask import current_app
import secrets

class DataEncryption:
    """Classe para criptografia de dados sensíveis"""
    
    def __init__(self, password=None):
        """Inicializa o sistema de criptografia"""
        if password is None:
            password = current_app.config.get('SECRET_KEY', 'default-key').encode()
        elif isinstance(password, str):
            password = password.encode()
        
        # Gera salt se não existir
        self.salt = os.environ.get('ENCRYPTION_SALT', secrets.token_hex(16)).encode()
        
        # Deriva chave de criptografia
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=self.salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        self.cipher = Fernet(key)
    
    def encrypt(self, data):
        """Criptografa dados"""
        if data is None:
            return None
        
        if isinstance(data, str):
            data = data.encode()
        
        encrypted_data = self.cipher.encrypt(data)
        return base64.urlsafe_b64encode(encrypted_data).decode()
    
    def decrypt(self, encrypted_data):
        """Descriptografa dados"""
        if encrypted_data is None:
            return None
        
        try:
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted_data = self.cipher.decrypt(encrypted_bytes)
            return decrypted_data.decode()
        except Exception:
            # Se não conseguir descriptografar, retorna o valor original
            # (para compatibilidade com dados não criptografados)
            return encrypted_data
    
    def hash_data(self, data):
        """Gera hash irreversível dos dados"""
        if data is None:
            return None
        
        if isinstance(data, str):
            data = data.encode()
        
        return hashlib.sha256(data + self.salt).hexdigest()

class FieldEncryption:
    """Classe para criptografia de campos específicos"""
    
    # Campos que devem ser criptografados
    ENCRYPTED_FIELDS = {
        'cpf', 'rg', 'certidao_nascimento', 'nis',
        'telefone_principal', 'telefone_secundario', 'email',
        'endereco_logradouro', 'endereco_numero', 'endereco_complemento',
        'endereco_bairro', 'endereco_cidade', 'endereco_cep',
        'historico_medico', 'documento_responsavel'
    }
    
    # Campos que devem ser apenas hasheados (para busca)
    HASHED_FIELDS = {
        'cpf_hash', 'rg_hash', 'email_hash'
    }
    
    def __init__(self):
        self.encryptor = DataEncryption()
    
    def encrypt_field(self, field_name, value):
        """Criptografa um campo se necessário"""
        if field_name in self.ENCRYPTED_FIELDS and value:
            return self.encryptor.encrypt(value)
        return value
    
    def decrypt_field(self, field_name, value):
        """Descriptografa um campo se necessário"""
        if field_name in self.ENCRYPTED_FIELDS and value:
            return self.encryptor.decrypt(value)
        return value
    
    def hash_field(self, field_name, value):
        """Gera hash de um campo se necessário"""
        if field_name in self.HASHED_FIELDS and value:
            return self.encryptor.hash_data(value)
        return value
    
    def encrypt_dict(self, data_dict):
        """Criptografa campos sensíveis em um dicionário"""
        if not isinstance(data_dict, dict):
            return data_dict
        
        encrypted_dict = data_dict.copy()
        
        for field_name, value in data_dict.items():
            if field_name in self.ENCRYPTED_FIELDS and value:
                encrypted_dict[field_name] = self.encrypt_field(field_name, value)
                
                # Gera hash para campos que precisam de busca
                if field_name == 'cpf':
                    encrypted_dict['cpf_hash'] = self.encryptor.hash_data(value)
                elif field_name == 'rg':
                    encrypted_dict['rg_hash'] = self.encryptor.hash_data(value)
                elif field_name == 'email':
                    encrypted_dict['email_hash'] = self.encryptor.hash_data(value)
        
        return encrypted_dict
    
    def decrypt_dict(self, data_dict):
        """Descriptografa campos sensíveis em um dicionário"""
        if not isinstance(data_dict, dict):
            return data_dict
        
        decrypted_dict = data_dict.copy()
        
        for field_name, value in data_dict.items():
            if field_name in self.ENCRYPTED_FIELDS and value:
                decrypted_dict[field_name] = self.decrypt_field(field_name, value)
        
        return decrypted_dict

class DataAnonymization:
    """Classe para anonimização de dados conforme LGPD"""
    
    # Campos que devem ser anonimizados
    ANONYMIZABLE_FIELDS = {
        'nome_completo': 'Nome Anonimizado',
        'nome_social': 'Nome Social Anonimizado',
        'cpf': '***.***.***-**',
        'rg': '**.***.***-*',
        'telefone_principal': '(**) ****-****',
        'telefone_secundario': '(**) ****-****',
        'email': 'anonimizado@exemplo.com',
        'endereco_logradouro': 'Endereço Anonimizado',
        'endereco_numero': '***',
        'endereco_complemento': 'Complemento Anonimizado',
        'endereco_bairro': 'Bairro Anonimizado',
        'endereco_cidade': 'Cidade Anonimizada',
        'endereco_cep': '*****-***',
        'historico_medico': 'Histórico médico anonimizado',
        'historico_educacional': 'Histórico educacional anonimizado',
        'observacoes': 'Observações anonimizadas'
    }
    
    def anonymize_field(self, field_name, value):
        """Anonimiza um campo específico"""
        if field_name in self.ANONYMIZABLE_FIELDS:
            return self.ANONYMIZABLE_FIELDS[field_name]
        return value
    
    def anonymize_dict(self, data_dict):
        """Anonimiza campos sensíveis em um dicionário"""
        if not isinstance(data_dict, dict):
            return data_dict
        
        anonymized_dict = data_dict.copy()
        
        for field_name, value in data_dict.items():
            if field_name in self.ANONYMIZABLE_FIELDS and value:
                anonymized_dict[field_name] = self.anonymize_field(field_name, value)
        
        # Adiciona flag de anonimização
        anonymized_dict['anonimizado'] = True
        anonymized_dict['data_anonimizacao'] = datetime.utcnow()
        
        return anonymized_dict
    
    def should_anonymize(self, record_date, retention_years=7):
        """Verifica se um registro deve ser anonimizado"""
        from datetime import datetime, timedelta
        
        if not record_date:
            return False
        
        cutoff_date = datetime.utcnow() - timedelta(days=retention_years * 365)
        
        if isinstance(record_date, str):
            record_date = datetime.fromisoformat(record_date.replace('Z', '+00:00'))
        
        return record_date < cutoff_date

def generate_encryption_key():
    """Gera uma nova chave de criptografia"""
    return Fernet.generate_key()

def validate_encrypted_data(encrypted_data):
    """Valida se os dados estão corretamente criptografados"""
    try:
        # Tenta decodificar base64
        base64.urlsafe_b64decode(encrypted_data.encode())
        return True
    except Exception:
        return False

# Instância global para uso na aplicação
field_encryption = FieldEncryption()
data_anonymization = DataAnonymization()

# Funções de conveniência
def encrypt_sensitive_data(data):
    """Função de conveniência para criptografar dados sensíveis"""
    return field_encryption.encrypt_dict(data)

def decrypt_sensitive_data(data):
    """Função de conveniência para descriptografar dados sensíveis"""
    return field_encryption.decrypt_dict(data)

def anonymize_data(data):
    """Função de conveniência para anonimizar dados"""
    return data_anonymization.anonymize_dict(data)

