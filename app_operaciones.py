import streamlit as st
from datetime import date, time
from pathlib import Path
from database import inicializar_db, consulta, ejecutar, conectar
from auth import mostrar_login, cerrar_sesion, hash_password
from styles import load_styles

st.set_page_config(page_title='TVO | Operaciones', page_icon='🚙', layout='wide')
inicializar_db(); load_styles()
if not mostrar_login(): st.stop()

# Registro de auditoría de marcaciones. Se crea de forma aditiva y segura;
# no elimina ni modifica salidas, asientos, usuarios ni la base existente.
def asegurar_historial_asientos():
    with conectar() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS movimientos_asientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asiento_id INTEGER NOT NULL,
                usuario_id INTEGER NOT NULL,
                estado_anterior TEXT,
                estado_nuevo TEXT,
                pasajero TEXT,
                telefono TEXT,
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.execute('''
            CREATE INDEX IF NOT EXISTS idx_movimientos_asiento_id
            ON movimientos_asientos(asiento_id, id)
        ''')

asegurar_historial_asientos()
RUTAS=['Omate → Arequipa','Arequipa → Omate']
GRUPOS=['OMATE','AREQUIPA']
rol=st.session_state.rol; grupo=st.session_state.grupo
logo=Path(__file__).parent/'assets'/'logo_TVO_sin_fondo.png'
with st.sidebar:
    if logo.exists(): st.image(str(logo),width='stretch')
    st.markdown('### TURISMO VIP OMATE')
    st.caption(f"Sesión: {st.session_state.nombre}")
    st.caption('Administrador' if rol=='admin' else f'Delegado · Flota {grupo or "SIN ASIGNAR"}')
    menu=['Resumen','Programar salidas','Control de asientos']
    if rol=='admin': menu += ['Vehículos','Conductores','Delegados']
    pagina=st.radio('OPERACIONES',menu)
    if st.button('Cerrar sesión',use_container_width=True): cerrar_sesion()

st.markdown('<div class="vip-header"><div><h1>TURISMO VIP OMATE S.A.C.</h1><p>Centro de operaciones · programación y control de flota</p></div></div>',unsafe_allow_html=True)

def filtro_grupo(alias='v'):
    return (f' AND {alias}.grupo=?', [grupo]) if rol!='admin' else ('',[])

def salidas_fecha(dia):
    extra,params=filtro_grupo('v')
    return consulta('''SELECT s.*,c.nombre conductor,v.placa,v.marca,v.modelo,v.color,v.capacidad,v.grupo
      FROM salidas s JOIN conductores c ON c.id=s.conductor_id JOIN vehiculos v ON v.id=s.vehiculo_id
      WHERE s.fecha=?'''+extra+' ORDER BY s.hora',(str(dia),*params))

if pagina=='Resumen':
    dia=st.date_input('Fecha de operaciones',date.today(),key='resumen_fecha'); ss=salidas_fecha(dia)
    ids=[x['id'] for x in ss]
    if ids:
        marks=','.join('?'*len(ids)); asientos=consulta(f"SELECT estado,COUNT(*) n FROM asientos WHERE salida_id IN ({marks}) GROUP BY estado",ids)
    else: asientos=[]
    counts={x['estado']:x['n'] for x in asientos}
    a,b,c,d=st.columns(4); a.metric('Salidas',len(ss)); b.metric('Disponibles',counts.get('Disponible',0)); c.metric('Reservados',counts.get('Reservado',0)); d.metric('Vendidos',counts.get('Vendido',0))
    st.markdown('---')
    if not ss: st.info('No hay salidas de esta flota para la fecha seleccionada.')
    for s in ss:
        st.markdown(f"<div class='panel'><b>{s['hora']} · {s['ruta']}</b><br>{s['placa']} · {s['marca']} {s['modelo']} · {s['conductor']}<br><span class='small-muted'>Flota {s['grupo']} · {s['capacidad']} pasajeros</span></div>",unsafe_allow_html=True)

elif pagina=='Vehículos':
    st.markdown('## REGISTRO DE VEHÍCULOS')
    with st.form('vehiculo_nuevo',clear_on_submit=True):
        x,y=st.columns(2); placa=x.text_input('Placa').strip().upper(); marca=y.text_input('Marca',value='Toyota'); modelo=x.text_input('Modelo'); color=y.text_input('Color',value='Blanco')
        capacidad=st.selectbox('Capacidad de pasajeros',[4,6]); propietario=st.selectbox('Flota propietaria',GRUPOS)
        ok=st.form_submit_button('GUARDAR VEHÍCULO',use_container_width=True)
    if ok:
        if not all([placa,marca.strip(),modelo.strip(),color.strip()]): st.error('Completa todos los datos.')
        else:
            try: ejecutar('INSERT INTO vehiculos(placa,marca,modelo,color,capacidad,grupo) VALUES(?,?,?,?,?,?)',(placa,marca.strip(),modelo.strip(),color.strip(),capacidad,propietario)); st.success('Vehículo registrado en la flota indicada.'); st.rerun()
            except Exception as e: st.error(f'No se pudo registrar. Verifica la placa. Detalle: {e}')
    st.markdown('### Flota registrada')
    vehiculos_registrados = consulta('SELECT * FROM vehiculos ORDER BY grupo,placa')
    if not vehiculos_registrados:
        st.info('Todavía no hay vehículos registrados.')
    else:
        st.caption(f"{len(vehiculos_registrados)} vehículo(s) registrado(s). Selecciona EDITAR únicamente en la unidad que deseas modificar.")
        for v in vehiculos_registrados:
            datos, accion = st.columns([6, 1.3])
            with datos:
                estado_texto = '🟢 Activo' if v['activo'] else '⚪ Inactivo'
                st.markdown(
                    f"**{v['placa']}**  ·  {v['marca']} {v['modelo']}  ·  "
                    f"{v['capacidad']} pasajeros  ·  Flota **{v['grupo'] or 'SIN ASIGNAR'}**  ·  {estado_texto}"
                )
            with accion:
                if st.button('✏️ EDITAR', key=f"editar_vehiculo_{v['id']}", use_container_width=True):
                    st.session_state['vehiculo_en_edicion'] = v['id']
                    st.rerun()
            st.divider()

        # El formulario aparece solo después de pulsar EDITAR en una unidad.
        id_edicion = st.session_state.get('vehiculo_en_edicion')
        if id_edicion is not None:
            vehiculo_edicion = next((v for v in vehiculos_registrados if v['id'] == id_edicion), None)
            if vehiculo_edicion is None:
                st.session_state.pop('vehiculo_en_edicion', None)
            else:
                st.markdown(f"### EDITANDO VEHÍCULO: {vehiculo_edicion['placa']}")
                st.caption('Solo el administrador puede modificar datos y cambiar la flota propietaria.')
                with st.form(f"form_editar_vehiculo_{vehiculo_edicion['id']}"):
                    c1, c2 = st.columns(2)
                    placa_edit = c1.text_input('Placa', value=vehiculo_edicion['placa']).strip().upper()
                    marca_edit = c2.text_input('Marca', value=vehiculo_edicion['marca'])
                    c3, c4 = st.columns(2)
                    modelo_edit = c3.text_input('Modelo', value=vehiculo_edicion['modelo'])
                    color_edit = c4.text_input('Color', value=vehiculo_edicion['color'])
                    capacidad_edit = st.selectbox(
                        'Capacidad de pasajeros', [4, 6],
                        index=[4, 6].index(vehiculo_edicion['capacidad']),
                        key=f"capacidad_editar_{vehiculo_edicion['id']}"
                    )
                    grupo_actual = vehiculo_edicion['grupo'] if vehiculo_edicion['grupo'] in GRUPOS else GRUPOS[0]
                    grupo_edit = st.selectbox(
                        'Flota propietaria', GRUPOS,
                        index=GRUPOS.index(grupo_actual),
                        key=f"grupo_editar_{vehiculo_edicion['id']}"
                    )
                    activo_edit = st.checkbox(
                        'Vehículo activo y disponible para programar salidas',
                        value=bool(vehiculo_edicion['activo']),
                        key=f"activo_editar_{vehiculo_edicion['id']}"
                    )
                    guardar_edicion = st.form_submit_button('GUARDAR MODIFICACIONES', use_container_width=True)

                cancelar_col, aviso_col = st.columns([1, 3])
                with cancelar_col:
                    if st.button('CANCELAR EDICIÓN', key=f"cancelar_edicion_{vehiculo_edicion['id']}", use_container_width=True):
                        st.session_state.pop('vehiculo_en_edicion', None)
                        st.rerun()
                with aviso_col:
                    st.caption('Cancelar cierra el formulario sin guardar cambios.')

                if guardar_edicion:
                    if not all([placa_edit, marca_edit.strip(), modelo_edit.strip(), color_edit.strip()]):
                        st.error('Completa todos los datos del vehículo.')
                    else:
                        placa_duplicada = consulta(
                            'SELECT id FROM vehiculos WHERE UPPER(placa)=? AND id<>?',
                            (placa_edit, vehiculo_edicion['id'])
                        )
                        if placa_duplicada:
                            st.error('Ya existe otro vehículo registrado con esa placa.')
                        else:
                            try:
                                ejecutar(
                                    'UPDATE vehiculos SET placa=?, marca=?, modelo=?, color=?, capacidad=?, grupo=?, activo=? WHERE id=?',
                                    (placa_edit, marca_edit.strip(), modelo_edit.strip(), color_edit.strip(),
                                     capacidad_edit, grupo_edit, int(activo_edit), vehiculo_edicion['id'])
                                )
                                st.session_state.pop('vehiculo_en_edicion', None)
                                st.success(f"Vehículo {placa_edit} actualizado y asignado a la flota {grupo_edit}.")
                                st.rerun()
                            except Exception as e:
                                st.error(f'No se pudieron guardar los cambios: {e}')

elif pagina=='Conductores':
    st.markdown('## CONDUCTORES Y VEHÍCULOS')
    vehiculos=consulta('SELECT * FROM vehiculos WHERE activo=1 ORDER BY placa')
    if not vehiculos: st.info('Primero registra los vehículos.')
    else:
        opts={f"{v['placa']} · {v['modelo']} · Flota {v['grupo'] or 'SIN ASIGNAR'}":v['id'] for v in vehiculos}
        with st.form('conductor_nuevo',clear_on_submit=True):
            nombre=st.text_input('Nombre completo'); dni=st.text_input('DNI (opcional)'); tel=st.text_input('Teléfono (opcional)'); veh=st.selectbox('Vehículo asignado',list(opts)); ok=st.form_submit_button('GUARDAR CONDUCTOR')
        if ok and nombre.strip(): ejecutar('INSERT INTO conductores(nombre,documento,telefono,vehiculo_id) VALUES(?,?,?,?)',(nombre.strip(),dni.strip(),tel.strip(),opts[veh])); st.success('Conductor registrado.'); st.rerun()
        elif ok: st.error('Ingresa el nombre del conductor.')
    for c in consulta('SELECT c.nombre,c.telefono,v.placa,v.grupo FROM conductores c JOIN vehiculos v ON v.id=c.vehiculo_id ORDER BY c.nombre'): st.write(f"**{c['nombre']}** · {c['placa']} · Flota {c['grupo'] or 'SIN ASIGNAR'}")

elif pagina=='Delegados':
    st.markdown('## CUENTAS Y PERMISOS DE DELEGADOS')
    with st.form('delegado_nuevo',clear_on_submit=True):
        nombre=st.text_input('Nombre del delegado'); username=st.text_input('Usuario'); password=st.text_input('Contraseña inicial',type='password'); propietario=st.selectbox('Flota que administra',GRUPOS); ok=st.form_submit_button('CREAR DELEGADO')
    if ok:
        if not nombre.strip() or not username.strip() or len(password)<8: st.error('Completa los campos. La contraseña debe tener al menos 8 caracteres.')
        else:
            try: ejecutar('INSERT INTO usuarios(username,password_hash,nombre,rol,grupo) VALUES(?,?,?,?,?)',(username.strip(),hash_password(password),nombre.strip(),'delegado',propietario)); st.success(f'Delegado creado para la flota {propietario}.'); st.rerun()
            except Exception as e: st.error(f'No se pudo crear la cuenta. Verifica el usuario. {e}')
    for u in consulta("SELECT nombre,username,grupo,activo FROM usuarios WHERE rol='delegado' ORDER BY nombre"): st.write(f"**{u['nombre']}** · {u['username']} · Flota {u['grupo'] or 'SIN ASIGNAR'} · {'Activo' if u['activo'] else 'Inactivo'}")

elif pagina=='Programar salidas':
    st.markdown('## PROGRAMAR SALIDA')
    extra,params=filtro_grupo('v')
    conductores=consulta('''SELECT c.id,c.nombre,v.id vehiculo_id,v.placa,v.modelo,v.color,v.capacidad,v.grupo
      FROM conductores c JOIN vehiculos v ON v.id=c.vehiculo_id WHERE c.activo=1 AND v.activo=1'''+extra+' ORDER BY c.nombre',params)
    if not conductores: st.warning('No hay conductores/vehículos disponibles para tu flota. El administrador debe registrar o asignar unidades.')
    else:
        with st.form('programar_salida',clear_on_submit=True):
            f=st.date_input('Fecha',date.today(),min_value=date.today()); h=st.time_input('Hora',time(10,0),step=300); ruta=st.selectbox('Ruta',RUTAS)
            cmap={f"{c['nombre']} · {c['placa']} · {c['modelo']} · {c['capacidad']} pasajeros":c for c in conductores}; elegido=st.selectbox('Conductor y vehículo',list(cmap)); ok=st.form_submit_button('CREAR SALIDA',use_container_width=True)
        if ok:
            c=cmap[elegido]; hh=h.strftime('%H:%M')
            choque=consulta("SELECT id FROM salidas WHERE fecha=? AND hora=? AND vehiculo_id=?",(str(f),hh,c['vehiculo_id']))
            if choque: st.error('Ese vehículo ya tiene una salida programada a esa hora.')
            else:
                with conectar() as conn:
                    cur=conn.execute('INSERT INTO salidas(fecha,hora,ruta,conductor_id,vehiculo_id,creado_por) VALUES(?,?,?,?,?,?)',(str(f),hh,ruta,c['id'],c['vehiculo_id'],st.session_state.usuario_id)); sid=cur.lastrowid
                    conn.executemany('INSERT INTO asientos(salida_id,numero) VALUES(?,?)',[(sid,n) for n in range(1,c['capacidad']+1)])
                st.success('Salida creada y asientos generados.'); st.rerun()

elif pagina=='Control de asientos':
    st.markdown('## CONTROL DE ASIENTOS')
    st.caption('Selecciona directamente el cuadrado blanco situado en el centro del asiento.')
    dia=st.date_input('Fecha de salidas',date.today(),key='control_fecha')
    ss=salidas_fecha(dia)
    if not ss:
        st.info('No hay salidas programadas para esta flota en esa fecha.')

    # Croquis integrado con botones nativos de Streamlit: el clic NO navega
    # a otra URL ni abre una pestaña nueva, por lo que conserva la sesión.
    POSICIONES={1:(281,194),2:(137,307),3:(214,307),4:(291,307),5:(171,477),6:(258,477)}
    COLORES={
        'Disponible':('#FFFFFF','#171717','#FFFFFF','0 0 8px #ffffff66'),
        'Reservado':('#FFC928','#171717','#FFC928','0 0 16px #ffc928, 0 0 28px #ffc92888'),
        'Vendido':('#168BFF','#FFFFFF','#168BFF','0 0 16px #168bff, 0 0 28px #168bff88'),
        'Bloqueado':('#F01843','#FFFFFF','#F01843','0 0 16px #f01843, 0 0 28px #f0184388'),
    }
    for s in ss:
        seats=consulta('SELECT * FROM asientos WHERE salida_id=? ORDER BY numero',(s['id'],))
        por_num={a['numero']:a for a in seats}
        libres=sum(a['estado']=='Disponible' for a in seats)
        ocupados=len(seats)-libres
        with st.expander(f"{s['hora']} · {s['ruta']} · {s['placa']} · {s['conductor']} · {ocupados}/{s['capacidad']} ocupados",expanded=True):
            st.progress(ocupados/len(seats) if seats else 0,text=f'Ocupación {ocupados}/{s["capacidad"]}')
            croquis=Path(__file__).parent/'assets'/('croquis_4_pasajeros.png' if s['capacidad']==4 else 'croquis_6_pasajeros.png')
            if not croquis.exists():
                st.error('Faltan los archivos del croquis dentro de la carpeta assets.')
            else:
                clase=f"croquis_{s['id']}"
                css=[f'<style>.st-key-{clase}{{position:relative!important;width:min(360px,100%)!important;margin:14px auto 22px auto!important;}}',
                     f'.st-key-{clase} [data-testid="stImage"] img{{width:100%!important;height:auto!important;display:block!important;filter:drop-shadow(0 12px 22px #0009);}}']
                for numero in range(1,s['capacidad']+1):
                    x,y=POSICIONES[numero]
                    bg,fg,borde,sombra=COLORES.get(por_num[numero]['estado'],COLORES['Disponible'])
                    nth=numero+1  # primer elemento del contenedor = imagen
                    css.append(
                        f'.st-key-{clase} [data-testid="stElementContainer"]:nth-child({nth}){{'
                        f'position:absolute!important;left:{x/429*100:.4f}%!important;top:{y/600*100:.4f}%!important;'
                        f'transform:translate(-50%,-50%)!important;width:38px!important;height:38px!important;z-index:5!important;'
                        f'margin:0!important;padding:0!important;}}'
                        f'.st-key-{clase} [data-testid="stElementContainer"]:nth-child({nth}) button{{'
                        f'width:38px!important;height:38px!important;min-height:38px!important;padding:0!important;'
                        f'border-radius:9px!important;border:2px solid {borde}!important;background:{bg}!important;'
                        f'color:{fg}!important;font-weight:900!important;box-shadow:{sombra},inset 0 0 5px #ffffff55!important;}}'
                    )
                css.append('</style>')
                st.markdown(''.join(css),unsafe_allow_html=True)
                with st.container(key=clase):
                    st.image(str(croquis),width=360)
                    for numero in range(1,s['capacidad']+1):
                        if st.button(str(numero),key=f"seat_click_{s['id']}_{numero}",help=f"Asiento {numero} · {por_num[numero]['estado']}"):
                            st.session_state['asiento_seleccionado']={
                                'salida_id':s['id'],'numero':numero,
                                'placa':s['placa'],'hora':s['hora'],'ruta':s['ruta']
                            }
                            st.rerun()
            st.caption('Frente arriba · timón y conductor a la izquierda · orden de asientos 1–6 según el croquis de referencia.')
            leyenda=st.columns(4)
            leyenda[0].markdown('⬜ Disponible')
            leyenda[1].markdown('🟨 Reservado')
            leyenda[2].markdown('🟦 Ocupado')
            leyenda[3].markdown('🟥 No disponible')

    seleccion=st.session_state.get('asiento_seleccionado')
    if seleccion and any(x['id']==seleccion['salida_id'] for x in ss):
        fila_asiento=consulta('SELECT * FROM asientos WHERE salida_id=? AND numero=?',(seleccion['salida_id'],seleccion['numero']))
        if fila_asiento:
            asiento_actual=fila_asiento[0]
            ultima=consulta('SELECT usuario_id FROM movimientos_asientos WHERE asiento_id=? ORDER BY id DESC LIMIT 1',(asiento_actual['id'],))
            ultimo_usuario=ultima[0]['usuario_id'] if ultima else None
            @st.dialog(f"GESTIÓN DEL ASIENTO {seleccion['numero']}",width='small')
            def ventana_asiento():
                st.markdown(f"**{seleccion['placa']} · {seleccion['hora']} · {seleccion['ruta']}**")
                st.write(f"Estado actual: **{asiento_actual['estado']}**")
                if rol=='admin':
                    accion=st.radio('¿Qué deseas hacer?',[
                        'Registrar pasajero','Solo reservar','Liberar asiento'
                    ],key=f"accion_admin_{seleccion['salida_id']}_{seleccion['numero']}")
                    with st.form(f"form_admin_asiento_{seleccion['salida_id']}_{seleccion['numero']}"):
                        nombre=st.text_input('Nombre del pasajero',value=asiento_actual['pasajero'] or '')
                        telefono=st.text_input('Teléfono de contacto',value=asiento_actual['telefono'] or '')
                        guardar=st.form_submit_button('GUARDAR',use_container_width=True)
                    if guardar:
                        if accion!='Liberar asiento' and not nombre.strip() and not telefono.strip():
                            st.error('Registra al menos el nombre o el teléfono para identificar la reserva.')
                        else:
                            nuevo_estado={'Registrar pasajero':'Vendido','Solo reservar':'Reservado','Liberar asiento':'Disponible'}[accion]
                            nuevo_nombre=None if nuevo_estado=='Disponible' else (nombre.strip() or None)
                            nuevo_telefono=None if nuevo_estado=='Disponible' else (telefono.strip() or None)
                            with conectar() as conn:
                                cur=conn.execute('UPDATE asientos SET estado=?,pasajero=?,telefono=? WHERE id=? AND estado=?',
                                    (nuevo_estado,nuevo_nombre,nuevo_telefono,asiento_actual['id'],asiento_actual['estado']))
                                if cur.rowcount:
                                    conn.execute('INSERT INTO movimientos_asientos(asiento_id,usuario_id,estado_anterior,estado_nuevo,pasajero,telefono) VALUES(?,?,?,?,?,?)',
                                        (asiento_actual['id'],st.session_state.usuario_id,asiento_actual['estado'],nuevo_estado,nuevo_nombre,nuevo_telefono))
                                else:
                                    st.error('El asiento cambió desde otra sesión. Actualiza el croquis e inténtalo nuevamente.')
                                    st.stop()
                            st.session_state.pop('asiento_seleccionado',None)
                            st.query_params.clear()
                            st.success(f'Asiento {seleccion["numero"]}: {nuevo_estado}.')
                            st.rerun()
                else:
                    st.info('Como delegado, solo marcas si el asiento ya está ocupado o si vuelve a quedar libre. No registras datos del pasajero.')
                    if asiento_actual['estado']=='Disponible':
                        if st.button('MARCAR COMO OCUPADO',use_container_width=True):
                            with conectar() as conn:
                                cur=conn.execute("UPDATE asientos SET estado='Vendido',pasajero=NULL,telefono=NULL WHERE id=? AND estado='Disponible'",(asiento_actual['id'],))
                                if cur.rowcount:
                                    conn.execute('INSERT INTO movimientos_asientos(asiento_id,usuario_id,estado_anterior,estado_nuevo,pasajero,telefono) VALUES(?,?,?,?,?,?)',
                                        (asiento_actual['id'],st.session_state.usuario_id,'Disponible','Vendido',None,None))
                                else:
                                    st.error('Este asiento acaba de cambiar en otra sesión. Actualiza el croquis.')
                                    st.stop()
                            st.session_state.pop('asiento_seleccionado',None); st.query_params.clear(); st.rerun()
                    elif asiento_actual['estado']=='Vendido' and ultimo_usuario==st.session_state.usuario_id:
                        if st.button('LIBERAR MI MARCACIÓN',use_container_width=True):
                            with conectar() as conn:
                                cur=conn.execute("UPDATE asientos SET estado='Disponible',pasajero=NULL,telefono=NULL WHERE id=? AND estado='Vendido'",(asiento_actual['id'],))
                                if cur.rowcount:
                                    conn.execute('INSERT INTO movimientos_asientos(asiento_id,usuario_id,estado_anterior,estado_nuevo,pasajero,telefono) VALUES(?,?,?,?,?,?)',
                                        (asiento_actual['id'],st.session_state.usuario_id,'Vendido','Disponible',None,None))
                            st.session_state.pop('asiento_seleccionado',None); st.query_params.clear(); st.rerun()
                    else:
                        st.warning('Este asiento ya está reservado, vendido o bloqueado por otra gestión. Consulta con el administrador para modificarlo.')
                if st.button('CERRAR',key=f"cerrar_dialogo_{seleccion['salida_id']}_{seleccion['numero']}",use_container_width=True):
                    st.session_state.pop('asiento_seleccionado',None)
                    st.query_params.clear()
                    st.rerun()
            ventana_asiento()

st.markdown('---'); st.caption('TURISMO VIP OMATE S.A.C. · Operaciones internas')
