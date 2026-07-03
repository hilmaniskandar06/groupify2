import streamlit as st
import pandas as pd
from sklearn.cluster import KMeans
import string
import io

# Konfigurasi halaman utama tanpa sidebar
st.set_page_config(
    page_title="APLIKASI PEMBAGIAN KELAS",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Menyembunyikan header (termasuk tombol titik tiga) dan tombol pembuka sidebar
st.markdown(
    """
    <style>
        header {
            visibility: hidden;
        }
        [data-testid="collapsedControl"] {
            display: none;
        }
        .block-container {
            padding-top: 1.5rem !important;
        }
    </style>
    """,
    unsafe_allow_html=True
)

# Membuat tata letak kolom untuk menempatkan toggle di pojok kanan atas
col1, col2 = st.columns([8, 2])
with col2:
    is_dark_mode = st.toggle("🌙 / ☀️", value=True)

# Mengatur CSS kustom untuk fitur Terang/Gelap
if is_dark_mode:
    st.markdown(
        """
        <style>
            .stApp, [data-testid="stHeader"] {
                background-color: #121212;
                color: #ffffff;
            }
            h1, h2, h3, p, label, div {
                color: #ffffff !important;
            }
            [data-testid="stFileUploadDropzone"] {
                background-color: #2a2a2a;
            }
        </style>
        """,
        unsafe_allow_html=True
    )
else:
    st.markdown(
        """
        <style>
            .stApp, [data-testid="stHeader"] {
                background-color: #ffffff;
                color: #000000;
            }
            h1, h2, h3, p, label, div {
                color: #000000 !important;
            }
        </style>
        """,
        unsafe_allow_html=True
    )

# Judul Utama Sesuai Sketsa
st.markdown("<h2 style='text-align: center; margin-bottom: 1.5rem;'>APLIKASI PEMBAGIAN KELAS</h2>", unsafe_allow_html=True)

# Fungsi callback saat uploader berubah (untuk mereset state)
def reset_state():
    if 'df_final' in st.session_state:
        del st.session_state['df_final']
    if 'processed' in st.session_state:
        del st.session_state['processed']

# Teks informasi format
st.markdown("Format File: Pastikan file Excel Anda memiliki kolom berikut: nim, nama, rata_tugas, rata_uts, rata_uas.")

# Menyediakan komponen drag-and-drop uploader file
uploaded_file = st.file_uploader("", type=["csv", "xlsx"], on_change=reset_state)

if uploaded_file is not None:
    try:
        # Membaca data
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
            
        # Mengubah nim menjadi string agar rata kiri di tabel
        if 'nim' in df.columns:
            df['nim'] = df['nim'].astype(str)
            
        # Validasi kolom
        required_columns = ["nim", "nama", "rata_tugas", "rata_uts", "rata_uas"]
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            st.markdown('<div style="padding: 1rem; border-radius: 0.5rem; background-color: #f8d7da; color: #091413; margin-bottom: 1rem;">Format kolom tidak sesuai. Harap periksa kembali struktur file Anda.</div>', unsafe_allow_html=True)
        elif df[required_columns].isnull().values.any():
            st.markdown('<div style="padding: 1rem; border-radius: 0.5rem; background-color: #f8d7da; color: #091413; margin-bottom: 1rem;">Data ditolak: Terdapat sel atau nilai yang kosong (hilang) pada kolom data. Pastikan seluruh data terisi dengan lengkap.</div>', unsafe_allow_html=True)
        else:
            total_siswa = len(df)
            duplicated_nims = df[df.duplicated(subset=['nim'])]['nim'].unique()
            
            if total_siswa == 0:
                st.markdown('<div style="padding: 1rem; border-radius: 0.5rem; background-color: #f8d7da; color: #091413; margin-bottom: 1rem;">File tidak memiliki data.</div>', unsafe_allow_html=True)
            elif len(duplicated_nims) > 0:
                nims_str = ", ".join([str(n) for n in duplicated_nims])
                st.markdown(f'<div style="padding: 1rem; border-radius: 0.5rem; background-color: #f8d7da; color: #091413; margin-bottom: 1rem;">Data ditolak: Terdapat duplikasi pada NIM. Harap periksa kembali NIM berikut: {nims_str}</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div style="padding: 1rem; border-radius: 0.5rem; background-color: #d4edda; color: #000000; margin-bottom: 1rem;">Data berhasil diunggah dan lolos validasi.</div>', unsafe_allow_html=True)
                
                # Menampilkan data awal (hanya nim dan nama) selalu
                st.dataframe(df[['nim', 'nama']], use_container_width=True, hide_index=True)
                
                # Cek apakah sudah diproses
                is_processed = st.session_state.get('processed', False)
                
                # Tombol MULAI di kanan (Disable jika sudah diproses)
                col_empty, col_btn = st.columns([8, 2])
                with col_btn:
                    if st.button("MULAI", use_container_width=True, disabled=is_processed):
                        with st.spinner("Data sedang diproses"):
                            # 1. Menghitung jumlah kelas
                            k_awal = total_siswa // 30
                            sisa = total_siswa % 30
                            
                            if sisa > k_awal:
                                kelas_final = k_awal + 1
                            else:
                                kelas_final = k_awal
                            
                            if total_siswa < 30:
                                if total_siswa >= 2:
                                    kelas_final = 2
                                else:
                                    kelas_final = 1
                            else:
                                kelas_final = max(1, kelas_final)
                                
                            # 2. K-Means Clustering
                            features = df[["rata_tugas", "rata_uts", "rata_uas"]].fillna(0)
                            n_clusters = min(3, total_siswa)
                            
                            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
                            df['klaster'] = kmeans.fit_predict(features)
                            
                            # 3. Stratified Shuffle Distribution
                            df['kelas'] = ""
                            
                            def get_class_name(index):
                                alphabet = string.ascii_uppercase
                                if index < 26:
                                    return f"Kelas {alphabet[index]}"
                                else:
                                    return f"Kelas {alphabet[(index // 26) - 1]}{alphabet[index % 26]}"
                                    
                            class_names = [get_class_name(i) for i in range(kelas_final)]
                            
                            class_idx = 0
                            for cluster_id in df['klaster'].unique():
                                cluster_data = df[df['klaster'] == cluster_id].sample(frac=1, random_state=42)
                                for idx in cluster_data.index:
                                    df.at[idx, 'kelas'] = class_names[class_idx % kelas_final]
                                    class_idx += 1
                            
                            # Saring hanya kolom nim, nama, kelas
                            df_final = df[['nim', 'nama', 'kelas']]
                            
                            st.session_state['df_final'] = df_final
                            st.session_state['class_names'] = class_names
                            st.session_state['original_filename'] = uploaded_file.name
                            st.session_state['processed'] = True
                            st.rerun()
                            
                # STATE 2: Sudah diproses, munculkan tabel hasil baru dan tombol UNDUH
                if is_processed:
                    df_final = st.session_state['df_final']
                    
                    st.markdown("### Hasil Pembagian Kelas")
                    
                    # Placeholder untuk informasi anggota agar muncul di atas tabel
                    info_placeholder = st.empty()
                    
                    # Tabel hasil interaktif
                    df_final_edited = st.data_editor(
                        df_final,
                        column_config={
                            "kelas": st.column_config.SelectboxColumn(
                                "Kelas",
                                options=st.session_state['class_names'],
                                required=True
                            )
                        },
                        disabled=['nim', 'nama'],
                        use_container_width=True,
                        hide_index=True,
                        key="data_editor_kelas"
                    )
                    
                    # Menghitung dan menampilkan jumlah anggota per kelas ke placeholder
                    class_counts = df_final_edited['kelas'].value_counts().sort_index()
                    
                    box_bg = "#2a2a2a" if is_dark_mode else "#f0f2f6"
                    box_border = "#444" if is_dark_mode else "#ccc"
                    text_color = "#ffffff" if is_dark_mode else "#000000"
                    
                    html_boxes = '<div style="display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 15px;">'
                    for cls, count in class_counts.items():
                        html_boxes += f'<div style="background-color: {box_bg}; border: 1px solid {box_border}; padding: 10px 15px; border-radius: 8px;"><span style="font-weight: bold; color: {text_color};">{cls}:</span> <span style="color: {text_color};">{count} anggota</span></div>'
                    html_boxes += '</div>'
                    info_placeholder.markdown(html_boxes, unsafe_allow_html=True)
                    
                    # Tombol UNDUH di kanan bawah
                    col_emp2, col_dl = st.columns([8, 2])
                    with col_dl:
                        buffer = io.BytesIO()
                        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                            df_final_edited.to_excel(writer, index=False)
                            
                        original_name = st.session_state.get('original_filename', 'data')
                        if "." in original_name:
                            base_name = original_name.rsplit(".", 1)[0]
                        else:
                            base_name = original_name
                            
                        st.download_button(
                            label="UNDUH",
                            data=buffer.getvalue(),
                            file_name=f"hasil {base_name}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True
                        )
                        
    except Exception as e:
        st.markdown(f'<div style="padding: 1rem; border-radius: 0.5rem; background-color: #f8d7da; color: #091413; margin-bottom: 1rem;">Terjadi kesalahan saat memproses data: {str(e)}</div>', unsafe_allow_html=True)
