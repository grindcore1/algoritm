fn min_max(values: &[i32; 5]) -> (i32, i32) {
    let mut minimum = values[0];
    let mut maximum = values[0];

    for &value in &values[1..] {
        if value < minimum {
            minimum = value;
        }
        if value > maximum {
            maximum = value;
        }
    }

    (minimum, maximum)
}

fn main() {
    let temperatures: [i32; 5] = [4, -3, 0, 7, -3];
    let (minimum, maximum) = min_max(&temperatures);

    println!("Минимальная температура: {minimum}");
    println!("Максимальная температура: {maximum}");
}
