import hashlib, hmac, secrets
import streamlit as st
from database import consulta, ejecutar

def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 200_000).hex()
    return f'{salt}${digest}'

def verificar_password(password, stored):
    try:
        salt, digest = stored.split('$', 1)
        candidate = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 200_000).hex()
        return hmac.compare_digest(candidate, digest)
    except Exception:
        return False

def inicializar_sesion():
    defaults = [('usuario',None),('usuario_id',None),('rol',None),('ruta',None),('nombre',None),('grupo',None)]
    for key, value in defaults:
        if key not in st.session_state: st.session_state[key] = value

def mostrar_login():
    inicializar_sesion()
    admins = consulta("SELECT id FROM usuarios WHERE rol='admin' LIMIT 1")
    if not admins:
        st.markdown('## Configuración inicial del administrador')
        st.info('Crea la cuenta principal. Luego podrás registrar los vehículos y delegados.')
        with st.form('crear_admin'):
            nombre=st.text_input('Nombre del administrador'); username=st.text_input('Usuario de acceso')
            password=st.text_input('Contraseña',type='password'); confirm=st.text_input('Repetir contraseña',type='password')
            ok=st.form_submit_button('CREAR ADMINISTRADOR',use_container_width=True)
        if ok:
            if not all([nombre.strip(),username.strip(),password]) or len(password)<8: st.error('Completa los campos. La contraseña debe tener al menos 8 caracteres.')
            elif password != confirm: st.error('Las contraseñas no coinciden.')
            else:
                ejecutar('INSERT INTO usuarios(username,password_hash,nombre,rol) VALUES(?,?,?,?)',(username.strip(),hash_password(password),nombre.strip(),'admin'))
                st.success('Administrador creado. Ingresa con tu cuenta.'); st.rerun()
        return False
    if st.session_state.usuario_id: return True
    st.markdown('## Acceso a Turismo VIP Omate')
    with st.form('login_form'):
        username=st.text_input('Usuario'); password=st.text_input('Contraseña',type='password')
        ok=st.form_submit_button('INGRESAR',use_container_width=True)
    if ok:
        rows=consulta('SELECT * FROM usuarios WHERE username=? AND activo=1',(username.strip(),))
        if rows and verificar_password(password,rows[0]['password_hash']):
            u=rows[0]
            for k,v in [('usuario_id',u['id']),('usuario',u['username']),('nombre',u['nombre']),('rol',u['rol']),('ruta',u['ruta']),('grupo',u['grupo'])]: st.session_state[k]=v
            st.rerun()
        else: st.error('Usuario o contraseña incorrectos, o cuenta desactivada.')
    return False

def cerrar_sesion():
    for key in ['usuario','usuario_id','rol','ruta','nombre','grupo']: st.session_state[key]=None
    st.rerun()
