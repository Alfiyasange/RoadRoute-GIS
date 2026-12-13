\# RoadRoute GIS – Road Network and Route Planning System



\## Project Overview

RoadRoute GIS is a GIS-based web application developed to visualize the road network of Panvel Town, Maharashtra, and find the shortest routes between selected locations.



The system uses OpenStreetMap road data and graph-based algorithms to support route planning.



\## Features

\- Interactive road network map of Panvel.

\- Road classification using different colours.

\- Search locations by name.

\- Select starting point and destination.

\- Calculate the shortest route.

\- Display route distance and road network information.

\- QGIS-compatible spatial data.



\## Technologies Used

\- \*\*Frontend:\*\* HTML, CSS, JavaScript, Leaflet.js

\- \*\*Backend:\*\* Python, Flask

\- \*\*Network Analysis:\*\* NetworkX

\- \*\*GIS:\*\* QGIS, GeoJSON

\- \*\*Map Data:\*\* OpenStreetMap



\## Project Structure

```text

RoadRoute-GIS/

├── app.py

├── build\_graph.py

├── download\_roads.py

├── requirements.txt

├── data/

│   ├── panvel\_roads.geojson

│   └── panvel\_roads.graphml

├── static/

│   ├── css/

│   └── js/

├── templates/

│   └── index.html

└── analysis/

```



\## Installation and Execution



1\. Clone the repository:



```bash

git clone https://github.com/Alfiyasange/RoadRoute-GIS.git

```



2\. Open the project directory:



```bash

cd RoadRoute-GIS

```



3\. Create a virtual environment:



```bash

python -m venv venv

```



4\. Activate the virtual environment on Windows:



```bash

venv\\Scripts\\activate

```



5\. Install dependencies:



```bash

python -m pip install -r requirements.txt

```



6\. Start the application:



```bash

python app.py

```



7\. Open your browser:



```text

http://127.0.0.1:5000

```



\## Study Area

\*\*Panvel Town, Maharashtra, India\*\*



\## Data Source

OpenStreetMap (OSM).



\## Project Purpose

This project demonstrates the application of Geographic Information Systems, road network modelling, and shortest-path algorithms in real-world route planning.



\---



\*\*Developed as an academic GIS project.\*\*

