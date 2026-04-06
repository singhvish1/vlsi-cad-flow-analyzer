#!/usr/bin/env perl
use strict;
use warnings;

my $file = shift @ARGV;
if (!defined $file) {
    die "Usage: perl netlist_stats.pl <netlist_file>\n";
}

open(my $fh, '<', $file) or die "Cannot open $file: $!\n";

my $inputs = 0;
my $outputs = 0;
my $gates = 0;
my $total_delay = 0.0;

while (my $line = <$fh>) {
    chomp $line;
    $line =~ s/^\s+|\s+$//g;
    next if $line eq '';
    next if $line =~ /^#/;

    my @tokens = split /\s+/, $line;
    my $keyword = uc($tokens[0]);

    if ($keyword eq 'INPUTS') {
        $inputs += scalar(@tokens) - 1;
    }
    elsif ($keyword eq 'OUTPUTS') {
        $outputs += scalar(@tokens) - 1;
    }
    elsif ($keyword eq 'GATE') {
        $gates += 1;
        my $delay = $tokens[-1];
        if ($delay =~ /^-?\d+(?:\.\d+)?$/) {
            $total_delay += $delay;
        }
    }
}

close($fh);

print "Netlist: $file\n";
print "Inputs: $inputs\n";
print "Outputs: $outputs\n";
print "Gates: $gates\n";
print sprintf("Total gate delay sum: %.3f\n", $total_delay);
