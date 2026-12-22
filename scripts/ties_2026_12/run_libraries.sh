#!/bin/bash
# Run worker_libraries.py for all implementations, once each, with a limit of 3600 s per process.
# usage: run_libraries.sh <folder with the environments> <input folder> <output folder> <part name> [<letters to repeat>]
# Every environment is a Python virtual environment on Linux. Each process has its own record of attempts, and each attempt
# its own log. A process that was started before is not started again, unless its letter is named after the part (for
# example "ci") and its first attempt did not complete.
here=$(cd "$(dirname "$0")" && pwd); environments=$1; input=$2; output=$3; part=$4; repeat=$5
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 ITK_GLOBAL_DEFAULT_NUMBER_OF_THREADS=1 PYTHONDONTWRITEBYTECODE=1
targets="1 1.5 2 3 0.997 1.499 1.999 2.999"
mkdir -p "$output"
run() {
  local name="$output/$part-$2" tried=0
  [ -e "$name.attempts" ] && tried=$(grep -c ' start$' "$name.attempts")
  if [ "$tried" -gt 1 ] || { [ "$tried" -eq 1 ] && { [[ "$repeat" != *$2* ]] || grep -q ' exit 0$' "$name.attempts"; }; }; then
    echo "$part-$2 was started before"; return; fi
  echo "$(date -u +%FT%TZ) start" >> "$name.attempts"
  timeout 3600 "$environments/$1/bin/python" -B "$here/worker_libraries.py" "$input" "$name.npz" "$3" $targets > "$name.$((tried + 1)).log" 2>&1
  local code=$?
  echo "$(date -u +%FT%TZ) exit $code" >> "$name.attempts"; echo "$part-$2 exit $code"
}
run libs a "SimpleITK 2.5.3,NiBabel" & run libs b "SciPy affine_transform" & run libs c "SciPy map_coordinates" & run libs d "nilearn" &
run libs e "MONAI float64" & run libs f "MONAI float32" & run libs g "TorchIO" & run ants h "ANTs" &
run v1.2.4 i "SimpleITK 1.2.4" & run v2.0.2 j "SimpleITK 2.0.2" &
wait
