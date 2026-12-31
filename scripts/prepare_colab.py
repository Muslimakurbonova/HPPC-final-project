"""Print the key Colab setup and execution commands for this project."""
print(r'''# In a fresh Google Colab notebook:
!apt-get -qq update && apt-get -qq install -y mpich
!pip -q install -r requirements.txt

# Upload arxiv-metadata-oai-snapshot.json using the Colab Files sidebar,
# or mount Google Drive and set DATA to the file path.
DATA = "/content/arxiv-metadata-oai-snapshot.json"

# Install this repository (after cloning it into /content):
%cd /content/arxiv_text_analytics_project
!pip -q install -e .

# Run the complete analysis using two independent parallel approaches:
!python -m textanalytics.cli run --input "$DATA" --out outputs/colab_multiprocessing --method multiprocessing --workers 2
!mpiexec -n 2 python -m textanalytics.cli run --input "$DATA" --out outputs/colab_mpi --method mpi

# Benchmarking writes the required CSV files itself:
!python -m textanalytics.benchmark --input "$DATA" --platform colab --workers 1,2 --strong-records 50000 --weak-records-per-worker 20000 --repeats 3 --out outputs/colab_scaling
''')
