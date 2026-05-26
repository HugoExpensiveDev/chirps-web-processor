import streamlit_authenticator as stauth
import yaml

# 1. Datos de usuarios
usernames = ['admin', 'k1ra']
passwords = ['admin123', 'p25_nayarit']
names = ['Administrador del Sistema', 'K1ra Operador']

# 2. Estructura del diccionario para el YAML (SIN hashes todavía)
data = {
    'credentials': {
        'usernames': {}
    },
    'cookie': {
        'expiry_days': 30,
        'key': 'chirps_secret_key', 
        'name': 'chirps_auth_cookie'
    }
}

# Llenar la estructura con texto plano temporalmente
for i in range(len(usernames)):
    data['credentials']['usernames'][usernames[i]] = {
        'name': names[i],
        'password': passwords[i], # Texto plano aquí primero
        'email': f"{usernames[i]}@example.com"
    }

# 3. HASHEAR LAS CONTRASEÑAS (Forma correcta v0.3+)
# El Hasher ahora procesa TODO el diccionario de credenciales de un golpe
stauth.Hasher.hash_passwords(data['credentials'])

# 4. Guardar el archivo final
with open('config_auth.yaml', 'w') as file:
    yaml.dump(data, file, default_flow_style=False)

print("✅ Archivo config_auth.yaml generado con éxito con Hasher v0.3+")