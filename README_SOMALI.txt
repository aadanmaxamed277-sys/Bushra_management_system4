BUSHRA MANAGEMENT SYSTEM — DHAMMEYSTIRKA MARXALADDA 1AAD

WAXA KU JIRA
- Website-ka Flask ee hadda jira.
- API v1 oo Android iyo Website ay xogta uga wada adeegsan karaan isla database-ka.
- Android app Kotlin + Jetpack Compose.
- Login, logout, luqadda Somali/English.
- Liiska qaybaha: arday, macallimiin, waalidiin, fasallo, maaddooyin, xaadirin,
  imtixaanno, lacagaha, mushaharka, kharashaadka, jadwal, fadhiga imtixaanka,
  fee rates/discounts, users, permissions, settings iyo promotion history.
- API CRUD ee qaybaha uu API-gu oggol yahay; users/permissions/settings iyo
  promotion_history waa read-only Android-ka marxaladdan.

MUHIIM: XOGTA IYO DATABASE
- Xogta website-ka iyo Android-ka waxay ku wada dhacayaan isla DATABASE_PATH.
- Render-ka hadda waxaa loo dejiyey SQLite Persistent Disk (/var/data/bushra_school.db).
- Tani waa hab online ah oo bilow ah; PostgreSQL migration wali lama samayn.
- Ha tirtirin bushra_school.db. Ka samee nuqul backup ka hor deployment.
- Marka hore deploy ku samee SQLite Persistent Disk; PostgreSQL waxaa lagu dari doonaa
  kadib marka backend-ka oo dhan laga raro sqlite3 una wareego database adapter taageera
  PostgreSQL. Kaliya beddelidda DATABASE_URL kuma filna, app.py iyo api.py hadda SQLite
  ayay si toos ah u isticmaalaan.

WINDOWS: WEBSITE LOCAL
1. Ku rakib Python 3.11 ama 3.12.
2. Extract All ku samee ZIP-kan.
3. Fur folder-ka Bushra_Management_System.
4. Laba jeer guji INSTALL_AND_RUN.bat.
5. Browser: http://127.0.0.1:5000
6. API health: http://127.0.0.1:5000/api/v1/health

WINDOWS: ANDROID APP
1. Ku rakib Android Studio stable iyo JDK 17.
2. Fur Android Studio > Open > dooro folder-ka android-app.
3. Sug Gradle Sync.
4. Fur android-app/app/build.gradle.kts.
5. Beddel YOUR-RENDER-URL.onrender.com URL-kaaga dhabta ah; ha ka tagin placeholder.
   Haddii aad ku tijaabinayso telefoon USB ku xiran, localhost-ka PC-ga toos looma adeegsan karo;
   isticmaal IP-ga LAN-ka PC-ga ama deploy HTTPS ah.
6. Run ku samee emulator/telefoon.
7. APK: Build > Build Bundle(s) / APK(s) > Build APK(s).

LOGIN Tijaabo (kaliya haddii database-ku yahay kii starter-ka oo aan password-ka la beddelin)
Username: admin
Password: Bushra@123
Beddel password-kan marka ugu horreysa ee aad gasho. Ha u adeegsan production.

ANDROID DATA ENTRY
- Dooro module.
- Riix + Add.
- Geli JSON fields-ka sida ay u qoran yihiin schema-ga website-ka.
- Edit wuxuu soo buuxinayaa xogta hadda jirta.
- Qaybaha read-only lagama abuuri karo ama wax lagama beddeli karo Android-ka.

DEPLOYMENT RENDER
- Ku xir GitHub repository.
- Render: New > Blueprint; dooro repository-ga.
- Hubi render.yaml iyo persistent disk.
- Marka deploy dhammaado, tijaabi /api/v1/health.
- Android build.gradle.kts geli URL-ka HTTPS ee Render.
- Samee backup joogto ah oo database-ka ah.

WAXYAABAHA AAN WELI LA SHEEGIN INAY DHAMMAADEN
- APK lama dhisin ama laguma tijaabin Android Studio halkan.
- Render deployment lama samayn; wuxuu u baahan yahay akoonkaaga iyo GitHub.
- PostgreSQL migration lama samayn.
- Android-ka data-entry wuxuu isticmaalaa JSON editor guud, ma aha foomam gaar ah oo field kasta leh.
- Qaybaha users, permissions, settings iyo promotion_history waa read-only API mobile-ka.
